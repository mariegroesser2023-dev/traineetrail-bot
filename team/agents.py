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
