"""TraineeTrail agents. One job each."""
import json, re, subprocess, os, glob, csv, collections, urllib.request
from pathlib import Path
from .core import Agent, Result
ROOT = Path(__file__).resolve().parent.parent

APP_FEATURES = ["weekly plan","video feedback","audition prep","self-introduction","interview practice","surprise challenge","mistake recovery",
 "open auditions","camera presence","outfit","parent guide","visual analysis","genre of the week","lyrics","flow on a beat","rap flow practice","step-by-step","timer","quiz","practice"]
BANNED = [r"\bguarantee", r"\d+\s?%", r"\bmillion", r"\busers? (love|got|improved)", r"\bresults? in \d", r"\bbefore and after\b", r"\bproven\b", r"\b#1\b", r"\bbest app\b", r"RiseStar", r"Debutly"]

class FactChecker(Agent):
    name = "fact-checker"; job = "no invented results, statistics or app features; correct app name"
    def run(self, story, ctx):
        text = json.dumps(story, ensure_ascii=False)
        bad = [p for p in BANNED if re.search(p, text, re.I)]
        pl = story.get("pitch_line", "")
        notes = [f"banned claim pattern: {p}" for p in bad]
        if pl and "TraineeTrail" not in pl: notes.append("pitch must start with the app name TraineeTrail")
        
        return Result(not notes, notes or ["no invented claims"])

class Director(Agent):
    name = "director"; job = "fills in missing set/camera/groove so videos differ from the last ones"; blocking = False
    SETS = ["stage","studio","bedroom","street"]; CAMS = ["sway","orbit","low","push","high"]
    def run(self, story, ctx):
        last = ctx.get("last_story") or {}
        ch = []
        if "set" not in story or story["set"] == last.get("set"):
            story["set"] = next(s for s in self.SETS if s != last.get("set")); ch.append("set="+story["set"])
        if "cam" not in story or story["cam"] == last.get("cam"):
            story["cam"] = next(c for c in self.CAMS if c != last.get("cam")); ch.append("cam="+story["cam"])
        return Result(True, ["changed " + ", ".join(ch)] if ch else ["variety ok"], {"story": story})

class QualityChecker(Agent):
    name = "quality-checker"; job = "checks the finished mp4: length, sound, silence, black screen"
    def run(self, path, ctx):
        notes = []
        def sh(c): return subprocess.run(c, capture_output=True, text=True).stderr + ""
        d = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],capture_output=True,text=True).stdout.strip()
        dur = float(d or 0)
        if not 12 <= dur <= 60: notes.append(f"length {dur:.0f}s is outside 12-60s")
        a = subprocess.run(["ffmpeg","-v","info","-i",str(path),"-af","silencedetect=n=-45dB:d=1.2","-f","null","-"],capture_output=True,text=True).stderr
        if "Audio:" not in a: notes.append("no audio track")
        sil = re.findall(r"silence_duration: ([\d.]+)", a)
        long = [float(x) for x in sil if float(x) > 2.5 and float(x) < dur - 1]
        if long: notes.append(f"{len(long)} silent gap(s) longer than 2.5 s")
        v = subprocess.run(["ffmpeg","-v","info","-i",str(path),"-vf","blackdetect=d=0.5:pix_th=0.05","-an","-f","null","-"],capture_output=True,text=True).stderr
        if "black_start" in v: notes.append("black screen found")
        return Result(not notes, notes or [f"ok, {dur:.0f}s, sound fine"], {"dur": dur})

class Analyst(Agent):
    name = "analyst"; job = "reads the queue and Instagram numbers, writes team/report.md"; blocking = False
    def run(self, _, ctx):
        q = collections.Counter(p.read_text().strip() for p in (ROOT/"queue").glob("*.fmt"))
        n = sum(q.values()); lines = [f"# Weekly report", f"Videos waiting in queue: **{n}**", ""]
        for k, v in q.most_common(): lines.append(f"- {k}: {v}")
        ch = q.get("challenge",0)+q.get("rhyme",0)
        lines += ["", f"Challenge-type videos (challenge + rhyme): {ch} of {n} (goal: about 1 in 3)."]
        if n and ch/n < .3: lines.append("➡ Make more challenge/rhyme videos: challenges got the most views.")
        if n <= 7: lines.append("➡ Queue is short: render or write new stories.")
        st = ROOT/"stats.csv"
        if st.exists():
            rows = list(csv.DictReader(st.open()))
            if rows: lines += ["", "Latest numbers you added (stats.csv):", str(rows[-1])]
        (ROOT/"team"/"report.md").write_text("\n".join(lines)+"\n")
        return Result(True, [f"queue {n}, challenges {ch}; report written"])

class Scriptwriter(Agent):
    name = "scriptwriter"; job = "writes new story ideas (needs ANTHROPIC_API_KEY secret; skips if missing)"; blocking = False
    def run(self, _, ctx):
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key: return Result(True, ["no API key set - skipped (ask Claude in chat for a new batch instead)"])
        ex = json.loads((ROOT/"stories"/"20_rhyme_win.json").read_text())
        nxt = max(int(p.name[:2]) for p in (ROOT/"stories").glob("[0-9][0-9]_*.json")) + 1
        learn = (ROOT/"learnings.md").read_text()[:3000]
        prompt = f"""Write ONE new short-video story as JSON for the app TraineeTrail (singing, dancing, rapping training; app is coming soon).
Rules: real app features only (weekly plan, video feedback, audition prep, genre of the week, lyrics, flow on a beat). No invented results or statistics. Pitch short, starts with TraineeTrail.
Same JSON fields as this example (format rhyme). Rhyme rows may have 1-5 rhymes in a list. Use a new topic. id must start with {nxt}_.
Learnings:\n{learn}\nExample:\n{json.dumps(ex)}\nAnswer with JSON only."""
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            data=json.dumps({"model": os.environ.get("TEAM_MODEL","claude-sonnet-5-5"), "max_tokens": 1500, "messages":[{"role":"user","content":prompt}]}).encode())
        txt = json.load(urllib.request.urlopen(req, timeout=60))["content"][0]["text"]
        story = json.loads(txt[txt.index("{"):txt.rindex("}")+1])
        for ag in (FactChecker(), SenseChecker()):
            r = ag.run(story, ctx)
            if not r.ok: return Result(False, [f"draft rejected by {ag.name}"] + r.notes)
        (ROOT/"stories"/f"{story['id']}.json").write_text(json.dumps(story, indent=1))
        return Result(True, [f"wrote {story['id']}"])

class SenseChecker(Agent):
    name = "sense-checker"; job = "asks: would a real person do/say this in this situation? (needs ANTHROPIC_API_KEY, otherwise skipped)"; blocking = False
    def run(self, story, ctx):
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key: return Result(True, ["no API key - checked by Claude in chat instead"])
        txt = json.dumps({k: story.get(k) for k in ("hook","question","options","answer","explain","reveal","rows")}, ensure_ascii=False)
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            data=json.dumps({"model": os.environ.get("TEAM_MODEL","claude-sonnet-5-5"), "max_tokens": 200, "messages":[{"role":"user","content":
              "Short social video for singers/dancers/rappers. Does every line make real-life sense (would a real person say or do this in this situation)? Is the right answer really right? Answer 'OK' or 'PROBLEM: <one sentence>'.\n"+txt}]}).encode())
        a = json.load(urllib.request.urlopen(req, timeout=60))["content"][0]["text"].strip()
        return Result(a.upper().startswith("OK"), [a])

class Guardian(Agent):
    name = "guardian"; job = "makes sure the videos arrive on time: restarts Jarvis, tells you if a slot is late"; blocking = False
    def run(self, _, ctx):
        import time, datetime as dt, bot
        st = json.loads((ROOT/"state.json").read_text()); now = time.time(); notes = []
        times = [v["posted"] for v in st["videos"].values() if "posted" in v]
        today = dt.datetime.now(bot.TZ)
        slots = [dt.datetime.combine(today.date(), dt.time(h), bot.TZ) for h in bot.slot_hours(today.date())]
        late = [s for s in slots if now - s.timestamp() > 15*60 and not any(t >= s.timestamp() - 3600 for t in times if True) and bot.posted_today(now, times) < bot.MAX_PER_DAY]
        ready = sum(1 for v in st["videos"].values() if v["status"] in ("waiting","approved") and v.get("format","abc") not in bot.HOLD_FORMATS)
        if late and ready:
            key = late[-1].strftime("%Y-%m-%d %H")
            if st.get("late_alert") != key:
                bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text=f"⚠️ The {late[-1]:%H:%M} video is late. I'm restarting Jarvis, it should arrive in a few minutes.")
                st["late_alert"] = key; (ROOT/"state.json").write_text(json.dumps(st, indent=1))
            notes.append(f"slot {late[-1]:%H:%M} late -> alerted")
        if ready == 0: notes.append("no videos ready!")
        return Result(not late, notes or ["on time"])

# ---------- more agents ----------
def llm(prompt, max_tokens=900):
    """Ask Claude through the API if ANTHROPIC_API_KEY is set, else return None."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key: return None
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        data=json.dumps({"model": os.environ.get("TEAM_MODEL","claude-sonnet-5-5"), "max_tokens": max_tokens, "messages":[{"role":"user","content":prompt}]}).encode())
    return json.load(urllib.request.urlopen(req, timeout=90))["content"][0]["text"].strip()

def brief(name, text):
    """No API key: leave a brief for Claude-in-chat to work through ('do the inbox')."""
    (ROOT/"team"/"inbox"/f"{name}.md").write_text(text+"\n")

class TrendScout(Agent):
    name = "trend-scout"; job = "finds what is trending in singing/dance/rap short videos"; blocking = False
    def run(self, _, ctx):
        q = "List 5 currently trending short-video formats or challenges for singers, dancers and rappers (Reels/TikTok). For each: name, one-line idea, how TraineeTrail (training app: weekly plan, video feedback, audition prep, rap flow practice) could fit WITHOUT inventing features. Plain words."
        a = llm(q)
        if a is None: brief("trend-scout", "TASK: web-search this week's trends for singing/dance/rap Reels. " + q); return Result(True, ["brief left in team/inbox (no API key)"])
        (ROOT/"team"/"trends.md").write_text(a+"\n"); return Result(True, ["trends.md written"])

class FeedbackReader(Agent):
    name = "feedback-reader"; job = "reads your Instagram numbers (stats.csv) and writes what to do more/less"; blocking = False
    def run(self, _, ctx):
        f = ROOT/"stats.csv"
        if not f.exists():
            f.write_text("video,format,set,views,likes,saves,comments,new_followers,avg_watch_s\n"); return Result(True, ["stats.csv created: add one line per posted video"])
        rows = list(csv.DictReader(f.open()))
        if not rows: return Result(True, ["stats.csv is empty"])
        by = collections.defaultdict(list)
        for r in rows:
            try: by[r["format"]].append(int(r["views"]))
            except Exception: pass
        avg = {k: sum(v)/len(v) for k, v in by.items() if v}
        best = sorted(avg, key=avg.get, reverse=True)
        out = "# What the numbers say\n" + "\n".join(f"- {k}: {avg[k]:.0f} views on average ({len(by[k])} videos)" for k in best)
        out += f"\n\n➡ Make MORE: {best[0]}" + (f". Make FEWER: {best[-1]}" if len(best) > 1 else "")
        (ROOT/"team"/"feedback.md").write_text(out+"\n"); return Result(True, [f"best format: {best[0]}"])

class HookTester(Agent):
    name = "hook-tester"; job = "scores the opening line of every story; writes 5 better openings if it is weak"; blocking = False
    def score(self, h):
        w = h.split(); s = 0; notes = []
        if len(w) <= 12: s += 1
        else: notes.append("too long (max 12 words)")
        if re.search(r"\b(you|your)\b|\?|\bstop\b|\bdon't\b|challenge|myth|\d", h, re.I): s += 1
        else: notes.append("no pull (question, 'you', 'stop', challenge, myth)")
        if not h.lower().startswith(("this video", "in this video", "hello", "hi ")): s += 1
        else: notes.append("starts slow")
        return s, notes
    def run(self, story, ctx):
        h = story.get("hook", "")
        if not h: return Result(True, ["no hook"])
        s, notes = self.score(h)
        if s >= 3: return Result(True, [f"hook ok ({s}/3): {h}"])
        a = llm(f"Weak hook for a short video: '{h}'. Topic: {story.get('question','')}. Write 5 stronger openers, max 12 words each, no invented claims. One per line.")
        if a: (ROOT/"team"/"inbox"/f"hooks_{story.get('id','x')}.md").write_text(a+"\n")
        else: brief("hooks_"+story.get("id","x"), f"TASK: write 5 stronger openers for story {story.get('id')}: '{h}'. Problems: {notes}")
        return Result(True, [f"hook weak ({s}/3): {', '.join(notes)} -> new openers requested"])

class ViewerTester(Agent):
    name = "viewer-tester"; job = "a stranger's test: from stills + sound, can they say what the video is and what to do?"; blocking = False
    def run(self, path, ctx):
        out = ROOT/"team"/"inbox"/(Path(str(path)).stem+"_stills.jpg")
        subprocess.run(["ffmpeg","-y","-v","error","-i",str(path),"-vf","fps=1/3,scale=270:-1,tile=6x2","-frames:v","1",str(out)])
        brief("viewer-test_"+Path(str(path)).stem, f"TASK: look at {out.name} (muted). Say in one sentence what this video is and what the viewer should do. If you cannot, the video fails.")
        return Result(True, ["contact sheet made, review requested"])

class CaptionWriter(Agent):
    name = "caption-writer"; job = "varied captions, a comment question and hashtags per format"; blocking = False
    TAGS = {"challenge": "#vocalchallenge #singing #holdthenote #singer #voicetraining", "rhyme": "#rapchallenge #freestyle #rapper #flow #bars",
            "myth": "#mythbusting #singingtips #voicetips #singer", "tip": "#singingtips #dancetips #practice #voicetraining",
            "callout": "#singer #dancer #audition #kpoptrainee", "learn": "#kpop #genre #stagepresence #audition", "abc": "#singer #dancer #quiz", "meme": "#relatable #singer #dancer #rapper #funny"}
    ASK = {"challenge": ["Comment how long you held it 👇", "Tag a friend and try it together 👇"], "rhyme": ["Comment your best line 👇", "Tag a friend and rap it together 👇"],
           "myth": ["Did you believe this one? Tell us below 👇", "Which myth should we bust next? 👇"], "tip": ["Save this for your next practice 👇", "Tried it? Tell us how it went 👇"],
           "callout": ["Is this you? Comment below 👇", "Tag someone who needs to see this 👇"], "learn": ["What do you think? Comment below 👇", "Save this for later 👇"],
           "abc": ["Which one are you? Comment below 👇"], "meme": ["Tag the friend who does this 👇", "Is this you? Comment ME or NOT ME 👇"]}
    def run(self, story, ctx):
        asks = self.ASK.get(story.get("format"), self.ASK["challenge"]); n = sum(ord(c) for c in story.get("id", "x")) % len(asks)
        base = story.get("caption", "").split("👇")[0].rstrip()
        for q in ("Comment your best line", "Comment your best one", "Comment A, B or C", "Which one are you"): base = base.split(q)[0].rstrip()
        cap = f"{base} {asks[n]}\n\nTraineeTrail: coming soon.\n{self.TAGS.get(story.get('format'), '#singing #dance #rap')} #traineetrail"
        return Result(True, ["caption ready"], {"caption": cap})

class CommentHelper(Agent):
    name = "comment-helper"; job = "drafts replies to your comments (you paste them into team/comments.txt, one per line)"; blocking = False
    def run(self, _, ctx):
        f = ROOT/"team"/"comments.txt"
        if not f.exists() or not f.read_text().strip(): return Result(True, ["no comments to answer"])
        txt = f.read_text()
        a = llm("Write a short, friendly reply (max 12 words, emojis ok, no promises about the app launch date) to each comment, one per line, same order:\n" + txt)
        if a is None: brief("comment-helper", "TASK: write short friendly replies to these comments:\n" + txt); return Result(True, ["brief left (no API key)"])
        (ROOT/"team"/"replies.md").write_text(a+"\n"); return Result(True, ["replies.md written"])

class SeriesPlanner(Agent):
    name = "series-planner"; job = "plans the next 7 days so people learn what comes when"; blocking = False
    PLAN = ["Mon: note challenge", "Tue: myth", "Wed: rap challenge", "Thu: tip", "Fri: dance or exercise challenge", "Sat: this-is-for-you", "Sun: genre of the week"]
    def run(self, _, ctx):
        q = collections.Counter(p.read_text().strip() for p in (ROOT/"queue").glob("*.fmt"))
        txt = "# Weekly plan (one idea per day, same day = same type)\n" + "\n".join("- " + p for p in self.PLAN)
        txt += "\n\nIn the queue now: " + ", ".join(f"{k} {v}" for k, v in q.items())
        (ROOT/"team"/"plan.md").write_text(txt + "\n"); return Result(True, ["plan.md written"])

class Summarizer(Agent):
    name = "summarizer"; job = "turns all the team's results into one short message for you"; blocking = False
    def run(self, _, ctx):
        import time
        def rd(n, k=6):
            f = ROOT/"team"/n
            return [l.strip("-# ").strip() for l in f.read_text().splitlines() if l.strip()][:k] if f.exists() else []
        st = json.loads((ROOT/"state.json").read_text()); now = time.time()
        waiting = [v for v in st["videos"].values() if v["status"] in ("waiting","approved")]
        sent = [v for v in st["videos"].values() if "posted" in v and v["posted"] > now - 7*86400]
        liked = sum(1 for v in st["videos"].values() if v.get("liked") is True)
        disliked = sum(1 for v in st["videos"].values() if v.get("liked") is False)
        L = ["📋 Summary", f"• Videos sent in the last 7 days: {len(sent)}", f"• Videos ready: {len(waiting)}"]
        if liked or disliked: L.append(f"• Your buttons: 👍 {liked}, 👎 {disliked}")
        for title, n in (("Numbers", "feedback.md"), ("Plan", "plan.md"), ("Queue", "report.md")):
            r = rd(n, 4)
            if r: L.append(f"• {title}: " + " | ".join(r[1:] if n != "plan.md" else r[1:5]))
        tasks = sorted(p.stem for p in (ROOT/"team"/"inbox").glob("*.md"))
        if tasks: L.append(f"• Waiting for Claude ('do the inbox'): {len(tasks)} task(s)")
        bad = [json.loads(l) for l in (ROOT/"team"/"log.jsonl").read_text().splitlines()[-20:] if l.strip()] if (ROOT/"team"/"log.jsonl").exists() else []
        fails = [b["item"] for b in bad if not b["ok"]]
        if fails: L.append("• ⚠️ Rejected by the team: " + ", ".join(fails[:3]))
        return Result(True, ["summary ready"], {"text": "\n".join(L)})

class Boss(Agent):
    name = "boss"; job = "inspects everything, fixes what it safely can, reports the rest"; blocking = False
    def gh(self, *a):
        r = subprocess.run(["gh", *a], capture_output=True, text=True, cwd=ROOT); return r.stdout.strip() if r.returncode == 0 else None
    def run(self, _, ctx):
        import time, py_compile
        problems, fixed, ok = [], [], []
        # 1. code compiles
        for f in list(ROOT.glob("*.py")) + list((ROOT/"team").glob("*.py")) + list((ROOT/"video_maker").glob("*.py")):
            try: compile(f.read_text(), str(f), "exec")
            except Exception as e: problems.append(f"code broken: {f.name}")
        # 2. state + queue consistency
        try: st = json.loads((ROOT/"state.json").read_text()); ok.append("state.json readable")
        except Exception as e: return Result(False, [f"state.json broken: {e}"])
        q = {p.stem for p in (ROOT/"queue").glob("*.mp4")}
        done = {v["name"][:-4] for v in st["videos"].values() if v["status"] in ("posted", "skipped")}
        for n in sorted(q - done):
            for ext in (".txt", ".fmt"):
                if not (ROOT/"queue"/(n+ext)).exists(): problems.append(f"queue/{n}{ext} missing")
            if not (ROOT/"stories"/(n+".json")).exists(): problems.append(f"story file missing for {n}")
            if (ROOT/"queue"/(n+".mp4")).stat().st_size < 200_000: problems.append(f"{n}.mp4 is tiny/broken")
        names = {v["name"] for v in st["videos"].values()}
        unreg = [n for n in q if n + ".mp4" not in names]
        if unreg: ok.append(f"{len(unreg)} new video(s) will be picked up by Jarvis: {', '.join(unreg[:3])}")
        lost = [n for n in json.loads((ROOT/"rendered.json").read_text()) if n not in q and n + ".mp4" not in names] if (ROOT/"rendered.json").exists() else []
        if lost: problems.append("rendered but missing from queue (lost): " + ", ".join(lost[:6]))
        todo = sorted(f.stem for f in (ROOT/"stories").glob("*.json") if f.stem not in q and f.stem + ".mp4" not in names)
        bs = ROOT/"team"/"boss_state.json"; bstate = json.loads(bs.read_text()) if bs.exists() else {}
        if todo:
            act = self.gh("run", "list", "-w", "render.yml", "--json", "status", "-q", '[.[]|select(.status=="in_progress" or .status=="queued" or .status=="pending")]|length')
            if act == "0" and time.time() - bstate.get("render_at", 0) > 3*3600:
                if self.gh("workflow", "run", "render.yml", "-f", "count=6", "-f", "story=" + ",".join(todo[:6])) is not None:
                    bstate["render_at"] = time.time(); bs.write_text(json.dumps(bstate)); fixed.append("started rendering: " + ", ".join(todo[:6]))
            elif act is None or act != "0": ok.append("videos are being made")
            else: problems.append("stories still without a video (render already tried): " + ", ".join(todo[:8]))
        # 3. last render / Jarvis liveness (needs gh)
        n = self.gh("run", "list", "-w", "jarvis.yml", "--json", "status", "-q", '[.[]|select(.status=="in_progress" or .status=="queued" or .status=="pending")]|length')
        if n is None: ok.append("(GitHub status not checked: no gh access here)")
        else:
            if n == "0":
                self.gh("workflow", "run", "jarvis.yml"); fixed.append("Jarvis was not running: restarted it")
            else: ok.append("Jarvis is running")
            for wf in ("render.yml", "team.yml", "watchdog.yml"):
                c = self.gh("run", "list", "-w", wf, "-L", "3", "--json", "conclusion", "-q", '[.[]|.conclusion]|join(",")')
                if c and c.split(",")[0] == "failure": problems.append(f"last run of {wf} FAILED")
        # 3b. every agent has a schedule, and keeps it
        sf = ROOT/"team"/"schedule.json"; sched = json.loads(sf.read_text()) if sf.exists() else {}
        for cls in Agent.__subclasses__():
            if cls.__name__ not in sched:
                sched[cls.__name__] = DEFAULT_SCHEDULE.get(cls.__name__, {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440})
                fixed.append(f"gave {cls.__name__} a schedule: {sched[cls.__name__]['every']}")
        sf.write_text(json.dumps(sched, indent=1))
        import datetime as _dt
        def age_min(wf):
            t = self.gh("api", f"repos/{os.environ.get('GITHUB_REPOSITORY', 'mariegroesser2023-dev/traineetrail-bot')}/actions/workflows/{wf}/runs?per_page=1", "-q", ".workflow_runs[0].created_at")
            if not t: return None
            return (_dt.datetime.now(_dt.timezone.utc) - _dt.datetime.fromisoformat(t.replace("Z", "+00:00"))).total_seconds() / 60
        late_wf = {}
        for agent, cfg in sched.items():
            wf, mx = cfg.get("how"), cfg.get("max_age_min")
            if cfg.get("special") == "secretary_day":
                import bot as _b; n = _dt.datetime.now(_b.TZ); start = (7*60+30) if _b.slot_hours(n.date())[0] == 8 else 9*60
                if n.hour*60 + n.minute > start + 45 and st.get("secretary_day") != str(n.date()): problems.append("the Secretary has not sent the morning message yet")
            elif wf and wf.startswith("task:") and mx and wf != "task:boss":
                task = wf[5:]; ss = ROOT/"team"/"sched_state.json"; last = json.loads(ss.read_text()).get(task) if ss.exists() else None
                if last is not None and time.time() - last > mx * 60 and task not in late_wf: late_wf[task] = f"{agent} is late (last run {(time.time()-last)/3600:.0f} h ago)"
        for task, why in late_wf.items():
            try:
                import scheduler; scheduler.tick(task); fixed.append(why + ": ran it now")
            except Exception as e: problems.append(why + f" and running it failed: {e}")
        # 3b2. videos you marked "picture or sound bad": re-make exactly those
        rw = [(d, v) for d, v in st["videos"].items() if v["status"] == "rework"]
        if rw:
            stems = [v["name"][:-4] for _, v in rw][:3]
            if self.gh("workflow", "run", "render.yml", "-f", f"count={len(stems)}", "-f", "story=" + ",".join(stems)) is not None:
                for d, v in rw[:3]: st["videos"][d]["status"] = "reworking"
                (ROOT/"state.json").write_text(json.dumps(st, indent=1)); fixed.append("re-making rejected videos: " + ", ".join(stems))
        rt = [v["name"][:2] for v in st["videos"].values() if v["status"] == "rework_text"]
        if rt: problems.append("videos need rewriting (your 👎 reasons): " + ", ".join(rt) + ". Write 'fix it' to Claude.")
        # 3c. how many days of videos are left?
        cd = Countdown().run(st, ctx)
        if not cd.ok:
            problems.append("COUNTDOWN: " + cd.notes[0] + ". Write 'make more videos' to Claude.")
            if bstate.get("meeting_at", 0) < time.time() - 24*3600 and self.gh("workflow", "run", "meeting.yml") is not None:
                bstate["meeting_at"] = time.time(); bs.write_text(json.dumps(bstate)); fixed.append("called an ideas meeting")
        # 4. is a slot overdue?
        g = Guardian().run(None, ctx)
        if not g.ok: problems.append("a video slot is late: " + "; ".join(g.notes))
        # 5. queue health
        ready = sum(1 for v in st["videos"].values() if v["status"] in ("waiting","approved") and v.get("format","abc") not in __import__("bot").HOLD_FORMATS)
        # 6. do the agents themselves work?
        lg = ROOT/"team"/"log.jsonl"
        if lg.exists():
            for l in lg.read_text().splitlines()[-30:]:
                try: e = json.loads(l)
                except Exception: continue
                for r in e.get("report", []):
                    if any("crashed" in x for x in r["notes"]): problems.append(f"agent {r['agent']} crashed: {r['notes'][0][:80]}")
        # 7. loudness sample of the newest video
        newest = max((ROOT/"queue").glob("*.mp4"), key=lambda p: p.stat().st_mtime, default=None)
        import shutil
        if newest and shutil.which("ffprobe"):
            qc = QualityChecker().run(newest, ctx)
            if not qc.ok: problems.append(f"{newest.name}: " + "; ".join(qc.notes))
        elif newest: ok.append("(video quality not checked here: no ffmpeg)")
        # bug hunt: the Boss runs the Bug Hunter itself, fixes what is safe and reports the rest
        try:
            bugs = BugHunter().run(None, {}).data.get("found", [])
            sf = ROOT/"state.json"; st2 = json.loads(sf.read_text()); changed = False
            for b in bugs:
                m = re.match(r"plan: (\S+) is not ready any more", b)
                if m and m.group(1) in st2.get("plan", []): st2["plan"].remove(m.group(1)); changed = True; fixed.append(f"took {m.group(1)} out of the plan (not ready)")
                else: problems.append("bug hunter: " + b)
            if changed: sf.write_text(json.dumps(st2, indent=1, ensure_ascii=False))
        except Exception as e: ok.append(f"(bug hunt skipped: {e})")
        # two reviewers (no AI key needed): do the stories make sense, and where would people scroll away?
        try:
            from .reviewers import StoryReviewer, ScrollWatcher
            ib = ROOT/"team"/"inbox"; ib.mkdir(exist_ok=True)
            for ag, fn, title in ((StoryReviewer(), "review_findings.md", "fix these stories so they make sense (rewrite the text, re-render only that video)"),
                                  (ScrollWatcher(), "scroll_risks.md", "these videos have moments where people scroll away: tighten them (shorter scenes, more movement, cut after the payoff)")):
                fnd = ag.run(None, {}).data.get("found", []); pf = ib/fn
                if fnd: pf.write_text(f"TASK: {title}\n" + "\n".join("- " + x for x in fnd) + "\n")
                elif pf.exists(): pf.unlink()
                if fnd: ok.append(f"{ag.name}: {len(fnd)} finding(s), written for Claude in team/inbox/{fn}")
        except Exception as e: ok.append(f"(reviewers skipped: {e})")
        if problems:  # leave a note for Claude: say 'fix it' in the chat and it is handled
            (ROOT/"team"/"inbox"/"boss_problems.md").write_text("TASK (Boss found, could not fix alone):\n" + "\n".join("- " + x for x in problems) + "\n")
        elif (ROOT/"team"/"inbox"/"boss_problems.md").exists(): (ROOT/"team"/"inbox"/"boss_problems.md").unlink()
        lines = (["✅ Everything works."] if not problems else ["⚠️ Found:"] + [f"- {p}" for p in problems])
        if fixed: lines += ["🔧 Fixed:"] + [f"- {x}" for x in fixed]
        (ROOT/"team"/"boss_report.md").write_text("\n".join(lines + ["", "Checked: " + "; ".join(ok)]) + "\n")
        return Result(not problems, lines, {"text": "\n".join(lines), "fixed": fixed, "problems": problems})

WARMUPS = ["Lip trills: blow air through relaxed lips and glide up and down for 1 minute.", "Humming sirens: hum from your lowest to your highest comfortable note and back, 5 times.",
 "Straw breathing: breathe in for 4 counts, out through pursed lips for 8 counts, 5 times.", "Yawn-sigh: yawn wide, then sigh down from a high to a low note, 5 times.",
 "Tongue twister: say 'red lorry, yellow lorry' 5 times, faster each time but clear.", "Five-note scale on 'ma': up and down, one half step higher each round, 4 rounds.",
 "Jaw release: gently massage your jaw, then sing 'ah' on one easy note for 10 seconds."]
RHYMES = [("light", "night, fight, bright"), ("flow", "go, show, glow"), ("fire", "higher, wire, desire"), ("dream", "team, beam, seem"), ("beat", "feet, heat, street"),
 ("stage", "page, age, cage"), ("mind", "find, kind, behind"), ("day", "play, way, say"), ("time", "rhyme, climb, prime")]
MOVES = ["Step-touch: step right, touch left foot next to it, then switch. 8 counts on a steady beat.", "Body roll: slowly roll from your chest down to your hips, 4 counts, then back up.",
 "Arm waves: let your arms ripple like a wave from one hand to the other, 8 counts.", "Freeze on 4: move for 3 counts, then hold a strong pose on count 4, 8 times.",
 "Grapevine: step right, cross left behind, step right, tap left. Then go left.", "Shoulder isolations: only the shoulders move, up-down, 8 counts, then forward-back.", "Spin practice: slow quarter turns on the ball of your foot, 4 each direction."]
MINI = ["Record yourself for 15 seconds singing anything. Do not delete it. Compare it with next week's.", "Write 4 lines about your day and end each one with a word that rhymes.",
 "Sing your favourite song once at half speed. Listen for every breath.", "Stand in front of a mirror and introduce yourself in 10 seconds, like at an audition.",
 "Dance for one whole song without stopping, even if it feels silly.", "Pick one thing you did badly last time and practise only that for 5 minutes."]
JOKES = ["Why did the singer bring a ladder? To reach the high notes.", "What do you call a dancer who never loses? A real step ahead.", "Why was the rapper cold? Too many freezing bars.",
 "Why did the microphone go to school? To be more well-spoken."]

class Secretary(Agent):
    name = "secretary"; job = "the morning message: what to post when, what needs attention, plus something fun"; blocking = False
    def run(self, state, ctx):
        import time, datetime as dt, bot
        now = dt.datetime.now(bot.TZ); today = now.date(); doy = today.toordinal()
        vids = list(state["videos"].values())
        slots = bot.slot_hours(today)
        sent = sorted((v for v in vids if "posted" in v and dt.datetime.fromtimestamp(v["posted"], bot.TZ).date() == today), key=lambda v: v["posted"])
        ok_status = ("approved", "waiting")
        ready = sorted((v for v in vids if v["status"] in ok_status and v.get("format", "abc") not in bot.HOLD_FORMATS), key=lambda v: (v.get("decided", 0), v["name"]))
        posted = sorted((v for v in vids if "posted" in v), key=lambda v: v["posted"]); plan = []
        pool = list(ready)
        for _ in range(max(0, len(slots) - len(sent))):
            if not pool: break
            c = bot.choose(pool, posted); plan.append(c); pool.remove(c); posted = posted + [dict(c, posted=time.time())]
        fmt = lambda v: f"{v['name'][:2]} {v['name'][3:-4].replace('_', ' ')} ({v.get('format', 'abc')})"
        L = [f"☀️ {today:%A, %d %B}"]
        if slots[0] == 10: L.append("Free day: videos come later.")
        todo = slots[len(sent):] if len(sent) < len(slots) else []
        L.append("🎬 Videos today: " + ", ".join([f"{h:02d}:00 ✅" for h in slots[:len(sent)]] + [f"{h:02d}:00 {v['name'][:2]}" for h, v in zip(todo, plan)]))
        if len(plan) < len(todo): L.append("⚠️ Not enough videos for every slot!")
        L.append(f"📦 {len(ready)} videos ready (about {len(ready)//max(len(slots),1)} days)")
        L += ["", "📈 " + account_line(state)]
        acc = state.get("account", [])
        att = []
        if len(ready) <= 7: att.append("Queue is short: tell Claude 'make more videos'.")
        if (ROOT/"team"/"inbox"/"boss_problems.md").exists(): att.append("The Boss found a problem: write 'fix it' to Claude.")
        if today.weekday() == 0 or not acc or (today - dt.date.fromisoformat(acc[-1]["date"])).days >= 7: att.append("Send me your numbers (followers, views, likes, saves).")
        open_t = [x for x in LAUNCH if x[0] not in set(state.get("launch_done", []))][:2]
        att += [f"App step {i}: {t.split('. ')[0].split(':')[0]} [{who}]" for i, t, who in open_t[:1]]
        if att: L += ["", "➡ Next"] + ["• " + x for x in att]
        return Result(True, ["morning message ready"], {"text": "\n".join(L)})


LAUNCH = [  # app launch checklist: (id, task, who)
 (1, "Check the name TraineeTrail: search the app stores, Instagram, TikTok and a trademark search for the same or similar names.", "you"),
 (2, "Get the Instagram handle traineetrail (done) and the same name on TikTok and YouTube so nobody takes it.", "you"),
 (3, "Fix the failing 'Build Android app' run on GitHub so the app builds again. Tell Claude: 'fix the app build'.", "Claude"),
 (4, "Test the app yourself for one week: go through weekly plan, video feedback and audition prep. Write down everything that is confusing.", "you"),
 (5, "Find 5 beta testers (friends who sing, dance or rap) and let them try it. Ask what they liked and what confused them.", "you"),
 (6, "Write a short privacy policy and terms. Needed for every app store, especially because the app records videos of people. Claude can draft it; a parent or adult should read it.", "Claude + adult"),
 (7, "Make a landing page with a waitlist (email or Telegram) and put the link in the Instagram bio, so 'coming soon' videos lead somewhere.", "Claude"),
 (8, "Make the store listing: name, 5 screenshots, a short description, the icon (the triangle with star is ready).", "Claude"),
 (9, "Google Play needs a developer account (one-time fee) and Apple needs a yearly paid one. Both need an adult (18+), so ask a parent or guardian.", "adult"),
 (10, "Pick a launch date and tell your followers in 3 videos before it. Claude will plan the countdown series.", "you + Claude"),
]
IDEAS = [
 "Add the waitlist link to your bio. Right now people who like the videos have nowhere to go.",
 "Make a 'building TraineeTrail' series: real clips of you testing the app. People like seeing something being built (only show real things).",
 "Ask followers in your Stories which challenge they want next (polls work in Stories).",
 "Pin your best challenge video to your profile so new visitors see it first.",
 "Reply to every comment in the first hour after posting. Replies help reach.",
 "Do a 7-day challenge series: same challenge each day, a little harder. People come back to see day 2, 3, 4.",
 "Ask 3 followers to send a video of themselves doing the challenge, and feature it (with their ok).",
 "Post a 'what is TraineeTrail?' video that shows only real screens from the app once the beta works.",
 "Put the same hook sentence in the first frame, the caption and the voice. Repeating it helps people remember it.",
 "Look at your 3 best videos by saves, not views. Saves mean 'I want to do this later': make more like those.",
 "Add 'Part 2' videos: if a challenge did well, make the next level of it.",
 "Collect all questions from comments and answer them in one video.",
]
def account_line(state):
    acc = state.get("account", [])
    if not acc: return "No numbers yet. Send e.g. 'followers 52 views 1300 likes 40'."
    last = acc[-1]; prev = next((a for a in reversed(acc[:-1]) if a["date"] < last["date"]), None)
    parts = []
    for k in ("followers", "views", "likes", "saves", "comments"):
        if k in last:
            d = f" ({last[k]-prev[k]:+d} since {prev['date']})" if prev and k in prev else ""
            parts.append(f"{k} {last[k]}{d}")
    return f"Latest ({last['date']}): " + ", ".join(parts)

def launch_text(state, only_open=False):
    done = set(state.get("launch_done", []))
    rows = [f"{'✅' if i in done else '⬜'} {i}. {t} [{who}]" for i, t, who in LAUNCH if not (only_open and i in done)]
    return "\n".join(rows) if rows else "All launch tasks done! 🎉"

class Countdown(Agent):
    name = "countdown"; job = "counts how many days of videos are left and warns the Boss"; blocking = False
    def run(self, state, ctx):
        import bot, datetime as dt
        ready = sum(1 for v in state["videos"].values() if v["status"] in ("waiting","approved") and v.get("format","abc") not in bot.HOLD_FORMATS)
        per_day = len(bot.slot_hours(dt.datetime.now(bot.TZ).date())) or 1
        days = ready / max(per_day, 1)
        level = "critical" if days <= 2 else "low" if days <= 5 else "ok"
        return Result(level == "ok", [f"{ready} videos = about {days:.0f} days left ({level})"], {"days": days, "level": level, "ready": ready})

DEFAULT_SCHEDULE = {   # agent -> how it is started and how old its last run may be (minutes)
    "Guardian": {"how": "task:guardian", "every": "every 10 min", "max_age_min": 45},
    "Boss": {"how": "task:boss", "every": "every hour", "max_age_min": 150},
    "Secretary": {"how": "jarvis loop", "every": "daily 07:30 (free days 09:00)", "special": "secretary_day"},
    "Countdown": {"how": "task:boss", "every": "hour (with the Boss)", "max_age_min": 180},
    "FeedbackReader": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "TrendScout": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "SeriesPlanner": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "Scriptwriter": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "Analyst": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "CommentHelper": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "Summarizer": {"how": "task:team_weekly", "every": "Monday 06:00", "max_age_min": 8*1440},
    "BugHunter": {"how": "task:boss", "every": "every hour (the Boss runs it)", "max_age_min": 180},
    "StoryReviewer": {"how": "task:boss", "every": "every hour (the Boss runs it)", "max_age_min": 180},
    "ScrollWatcher": {"how": "task:boss", "every": "every hour (the Boss runs it)", "max_age_min": 180},
    "IdeasMeeting": {"how": "task:ideas_meeting", "every": "Thursday 16:00 and when videos run low", "max_age_min": 8*1440},
    "FactChecker": {"how": "render.yml", "every": "before every new video"}, "QualityChecker": {"how": "render.yml", "every": "after every new video"},
    "Director": {"how": "render.yml", "every": "before every new video"}, "HookTester": {"how": "render.yml", "every": "before every new video"},
    "ViewerTester": {"how": "render.yml", "every": "after every new video"}, "SenseChecker": {"how": "render.yml", "every": "before every new video"},
    "CaptionWriter": {"how": "render.yml", "every": "for every new video"},
}

class BugHunter(Agent):
    name = "bug-hunter"; job = "searches the code, stories, queue and plan for bugs and flaws"; blocking = False
    def run(self, _, ctx):
        found = []
        # 1. code: syntax + undefined names (pyflakes if present) + the bot's own tests
        files = [str(f) for d in (ROOT, ROOT/"team") for f in d.glob("*.py")]
        try:
            r = subprocess.run(["python3", "-m", "pyflakes", *files], capture_output=True, text=True, cwd=ROOT, timeout=60)
            for l in r.stdout.splitlines():
                if "undefined name" in l or "syntax" in l.lower() or "redefinition" in l: found.append("code: " + l.replace(str(ROOT)+"/", ""))
        except Exception: pass
        if (ROOT/"test_bot.py").exists():
            try:
                r = subprocess.run(["python3", "test_bot.py"], capture_output=True, text=True, cwd=ROOT, timeout=200)
                if r.returncode or "ALL CHECKS PASSED" not in r.stdout: found.append("test_bot.py fails: " + (r.stdout + r.stderr)[-200:].replace("\n", " "))
            except Exception as e: found.append(f"test_bot.py could not run: {e}")
        # 2. stories: valid JSON, 8 scenes' worth of fields, no banned claims, no leftover placeholders
        for f in sorted((ROOT/"stories").glob("*.json")):
            try: txt = f.read_text(); json.loads(txt)
            except Exception as e: found.append(f"story {f.name}: invalid JSON"); continue
            for pat in BANNED:
                if re.search(pat, txt, re.I): found.append(f"story {f.name}: banned claim /{pat}/")
            if re.search(r"TODO|lorem|XXX|undefined|\"null\"", txt, re.I): found.append(f"story {f.name}: placeholder text")
            try:   # a note challenge must name the note it really plays
                d_ = json.loads(txt)
                if d_.get("format") == "challenge" and d_.get("note"):
                    nm = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"][d_["note"] % 12]
                    shown = " ".join(str(d_.get(k, "")) + " " + str((d_.get(k) or {}).get("text", "") if isinstance(d_.get(k), dict) else "") for k in ("hook", "question", "caption", "tag1", "tag2"))
                    named = set(re.findall(r"(?:note|hold|this is|low|middle)\s+(?:a\s+)?(?:note\s+)?([A-G])\b", shown, re.I))
                    if any(x.upper() != nm[0] for x in named): found.append(f"story {f.name}: names note {sorted(named)} but plays {nm}")
            except Exception: pass
        # 3. state vs queue vs plan
        try:
            st = json.loads((ROOT/"state.json").read_text())
            byname = collections.defaultdict(list)
            for v in st.get("videos", {}).values():
                byname[v.get("name")].append(v.get("status"))
                if v.get("status") in ("waiting", "approved") and not (ROOT/"queue"/v.get("name", "?")).exists(): found.append(f"{v.get('name')}: marked ready but file missing")
            for n in st.get("plan", []):
                if not any(s in ("waiting", "approved") for s in byname.get(n, [])): found.append(f"plan: {n} is not ready any more")
            if len(set(st.get("plan", []))) != len(st.get("plan", [])): found.append("plan: duplicate video")
        except Exception as e: found.append(f"state.json unreadable: {e}")
        # 4. queue: broken or silent files, duplicates of the same story
        seen = collections.Counter()
        for f in (ROOT/"queue").glob("*.mp4"):
            if f.stat().st_size < 200_000: found.append(f"{f.name}: file suspiciously small")
            seen[re.sub(r"^\d+_", "", f.stem)] += 1
        found += [f"queue: {k} exists twice" for k, c in seen.items() if c > 1]
        return Result(not found, found[:15], {"found": found})
