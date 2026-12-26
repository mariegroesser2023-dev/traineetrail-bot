"""Keeps Jarvis awake for ~5.5 hours: runs bot.py every few seconds (so it sends exactly at 08:00 / 17:00 Berlin
and answers button taps quickly), saves state, then starts the next run of itself."""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

END = time.time() + 5.6 * 3600

def sh(*a, check=False):
    return subprocess.run(a, capture_output=True, text=True, check=check)

def save_state():
    if sh("git", "status", "--porcelain", "state.json", "team", "stats.csv").stdout.strip():
        sh("git", "add", "state.json", "team", "stats.csv")
        sh("git", "commit", "-m", "update state")
        for _ in range(3):
            sh("git", "pull", "--rebase", "--autostash")
            if sh("git", "push").returncode == 0:
                break

last_slow = 0
while time.time() < END:
    slow = time.time() - last_slow >= 60          # every minute: pull, scheduler, save. In between: only answer Telegram (fast)
    if slow:
        sh("git", "pull", "--rebase", "--autostash"); last_slow = time.time()
    r = sh("python3", "bot.py")
    if r.returncode:
        print((r.stderr or "")[-400:], flush=True)
    if slow:
        try:
            import scheduler; scheduler.tick()      # guardian every 10 min, boss hourly, weekly team, Thursday ideas meeting
        except Exception as e:
            print("scheduler failed:", e, flush=True)
        save_state()
    time.sleep(6)

sh("gh", "workflow", "run", "jarvis.yml")
