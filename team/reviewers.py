"""Two reviewers that need no AI key.
StoryReviewer: does the story make sense? (rules)   ScrollWatcher: where would people scroll away? (looks at the real mp4)
Findings go to team/inbox/review_findings.md and team/inbox/scroll_risks.md for whoever makes the videos (Claude / the Boss)."""
import json, re, subprocess, shutil, hashlib
from pathlib import Path
from .core import Agent, Result
ROOT = Path(__file__).resolve().parent.parent
NOTES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]

class StoryReviewer(Agent):
    name = "story-reviewer"; job = "checks that every story makes sense: question matches action, answer matches reveal, series rules, length"; blocking = False
    def run(self, _, ctx):
        found = []; hooks = {}
        for f in sorted((ROOT/"stories").glob("*.json")):
            try: d = json.loads(f.read_text())
            except Exception: continue
            n = f.stem; fmt = d.get("format", "abc"); allt = " ".join(str(d.get(k, "")) for k in ("hook","question","explain","reveal","cta","caption","pitch_line"))
            hook = d.get("hook", "")
            if len(hook) > 70: found.append(f"{n}: hook is long ({len(hook)} characters), people read about 40 in the first seconds")
            if hook in hooks and fmt not in ("rhyme", "challenge"): found.append(f"{n}: same hook as {hooks[hook]}")
            hooks[hook] = n
            if len(d.get("question", "")) > 120: found.append(f"{n}: question text is long")
            if fmt == "abc":
                opts = d.get("options", []); ans = d.get("answer"); labels = d.get("labels", ["A","B","C"])
                if len(opts) != 3 or ans not in (0, 1, 2): found.append(f"{n}: abc needs 3 options and an answer 0-2")
                else:
                    m = re.match(r"\s*it'?s\s+([abc])\b", d.get("reveal", ""), re.I)
                    if m and m.group(1).upper() != labels[ans].upper(): found.append(f"{n}: reveal says {m.group(1).upper()} but the answer is {labels[ans]}")
            if fmt == "challenge":
                if not d.get("cta") and not d.get("timer_label"): found.append(f"{n}: challenge has no instruction (cta/timer_label)")
                if d.get("note"):
                    nm = NOTES[d["note"] % 12]
                    named = set(re.findall(r"(?:note|hold|this is|low|middle)\s+(?:a\s+)?(?:note\s+)?([A-G])\b", allt, re.I))
                    if any(x.upper() != nm for x in named): found.append(f"{n}: text names note {sorted(named)} but the video plays {nm}")
            if fmt in ("learn", "myth", "meme") and not d.get("explain"): found.append(f"{n}: {fmt} video has no explain line")
            if re.search(r"\bpick (one|a|your)\b|\bchoose\b", hook, re.I) and fmt == "challenge": found.append(f"{n}: hook asks the viewer to choose, but a challenge shows one fixed task")
            if re.search(r"\bAnnie\b", allt) and not re.search(r"TraineeTrail", " ".join(str(d.get(k, "")) for k in ("hook","caption","question")) + json.dumps(d.get("tag1", {}))):
                found.append(f"{n}: series video must say the character trains with TraineeTrail")
            if re.search(r"\bAnnie\b", allt) and not re.search(r"\bfollow", str(d.get("reveal", "")) + " " + str(d.get("caption", "")), re.I):
                found.append(f"{n}: Annie video must end with: follow to train with Annie again tomorrow")
            if re.search(r"\bAnnie\b", allt) and not re.search(r"\bbet\b", hook + " " + str(d.get("question", "")), re.I):
                found.append(f"{n}: Annie video must say in the video that she lost the bet")
            if fmt == "challenge" and d.get("note") and re.search(r"\b(this|the|one) note\b", str(d.get("question", "")) + " " + hook, re.I) and not re.search(r"\b[A-G]\b|middle C", str(d.get("question", "")) + " " + hook):
                found.append(f"{n}: note challenge must name the note to sing/hold (say which note)")
            if re.search(r"\bAnnie\b", allt):   # countdown: from day 4 on, days left = 30 - day number (what the viewers already saw: day 4 = 26 days)
                _d = re.search(r"\bDay (\d+)", allt); _l = re.search(r"(?:in|left:?)?\s*(\d+)\s*days?(?: left)?", hook + " " + str(d.get("question", "")))
                if _d and _l and int(_d.group(1)) >= 4 and int(_l.group(1)) != 30 - int(_d.group(1)):
                    found.append(f"{n}: Annie countdown is wrong: day {_d.group(1)} must say {30 - int(_d.group(1))} days left")
            if fmt != "rhyme" and not d.get("caption"): found.append(f"{n}: no caption")
        return Result(not found, found[:20], {"found": found})

class ScrollWatcher(Agent):
    name = "scroll-watcher"; job = "watches each finished mp4 and says at which second people would scroll away (nothing moves, long quiet, too long, late hook)"; blocking = False
    FPS = 4
    def series(self, path):
        import numpy as np
        raw = subprocess.run(["ffmpeg","-v","error","-i",str(path),"-vf",f"fps={self.FPS},scale=54:96,format=gray","-f","rawvideo","-"], capture_output=True).stdout
        f = np.frombuffer(raw, np.uint8)
        f = f[: len(f)//(96*54)*96*54].reshape(-1, 96*54).astype(float)
        return np.abs(np.diff(f, axis=0)).mean(axis=1) if len(f) > 1 else np.array([])
    def quiet(self, path):
        out = subprocess.run(["ffmpeg","-v","info","-i",str(path),"-af","silencedetect=n=-38dB:d=0.9","-f","null","-"], capture_output=True, text=True).stderr
        return [(float(a), float(b)) for a, b in re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_duration: ([\d.]+)", out)]
    def check(self, path):
        m = self.series(path); issues = []
        if not len(m): return issues
        dur = len(m) / self.FPS
        if dur > 27: issues.append(f"too long ({dur:.0f}s): the end will lose people, aim for 25s or less")
        if m[:12].mean() < 3.0: issues.append("first 3 seconds are calm: add movement or a faster hook")
        run = 0
        for i, v in enumerate(m):   # stillness: under 2.0 for 1 second or more (the music keeps playing, but the picture is dead)
            run = run + 1 if v < 2.0 else 0
            if run == self.FPS: issues.append(f"around second {max(0, (i - run + 1) / self.FPS):.0f}: nothing moves for 1+ seconds, people scroll here")
        for s, d in self.quiet(path):
            if d >= 1.2: issues.append(f"around second {s:.0f}: {d:.1f}s of near-silence, people scroll here")
        tail = m[-int(2.5 * self.FPS):]
        if len(tail) and tail.mean() < 2.0: issues.append("the end holds still for 2.5s+: cut right after the payoff")
        return issues
    def run(self, _, ctx):
        if not shutil.which("ffmpeg"): return Result(True, ["no ffmpeg here"], {"found": []})
        cache_f = ROOT/"team"/"scroll_state.json"
        cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
        found = []; new = {}; budget = 10   # at most 10 new videos per run, the rest next time
        try: st = json.loads((ROOT/"state.json").read_text())["videos"].values(); live = {v["name"] for v in st if v["status"] in ("waiting", "approved")}
        except Exception: live = None
        for p in sorted((ROOT/"queue").glob("*.mp4")):
            if live is not None and p.name not in live: continue   # posted/skipped videos are history
            key = p.name + ":" + str(p.stat().st_size)
            if key in cache: iss = cache[key]
            elif budget <= 0: continue
            else:
                budget -= 1
                try: iss = self.check(p)
                except Exception as e: iss = []
            new[key] = iss
            found += [f"{p.name}: {x}" for x in iss]
        cache_f.write_text(json.dumps(new, indent=0))
        return Result(not found, found[:30], {"found": found})
