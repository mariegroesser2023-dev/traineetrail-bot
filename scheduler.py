"""Runs the team's agents at their times from inside the Jarvis loop (GitHub's own timers are often hours late;
this loop wakes every minute). Called once a minute by jarvis_loop.py. Last-run times are in team/sched_state.json."""
import json, os, subprocess, sys, time, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parent; TZ = ZoneInfo("Europe/Berlin"); F = ROOT/"team"/"sched_state.json"

TASKS = {  # name: (script, rule)   rule: ("every", minutes) | ("weekly", weekday, hour) with weekday Mon=0
    "guardian": ("team/run_guardian.py", ("every", 10)),
    "boss": ("team/run_boss.py", ("every", 60)),
    "bughunt": ("team/run_bughunt.py", ("every", 360)),
    "team_weekly": ("team/run_weekly.py", ("weekly", 0, 6)),
    "ideas_meeting": ("team/run_meeting.py", ("weekly", 3, 16)),
}
def due(name, rule, last, now):
    if rule[0] == "every": return now.timestamp() - last >= rule[1] * 60
    _, wd, hr = rule
    slot = now.replace(hour=hr, minute=0, second=0, microsecond=0) - dt.timedelta(days=(now.weekday() - wd) % 7)
    if slot > now: slot -= dt.timedelta(days=7)
    return last < slot.timestamp()           # the latest weekly slot has passed and was not run yet
def tick(only=None):
    st = json.loads(F.read_text()) if F.exists() else {}
    now = dt.datetime.now(TZ)
    for name, (script, rule) in TASKS.items():
        if only and name != only: continue
        last = st.get(name, 0 if rule[0] == "every" else time.time())   # first start: weekly tasks wait for their next slot
        if name not in st and rule[0] == "weekly": st[name] = last; continue
        if only or due(name, rule, last, now):
            st[name] = time.time()
            try:
                r = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True, timeout=240)
                print(f"[scheduler] {name} -> exit {r.returncode}", flush=True)
                if r.returncode: print((r.stderr or "")[-300:], flush=True)
            except Exception as e:
                print(f"[scheduler] {name} crashed: {e}", flush=True)
    F.parent.mkdir(exist_ok=True); F.write_text(json.dumps(st, indent=1))
if __name__ == "__main__":
    tick(sys.argv[1] if len(sys.argv) > 1 else None)
