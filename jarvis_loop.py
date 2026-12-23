"""Keeps Jarvis awake for ~5.5 hours: runs bot.py every minute (so it sends exactly at 08:00 / 17:00 Berlin
and answers button taps quickly), saves state, then starts the next run of itself."""
import os, subprocess, time

END = time.time() + 5.6 * 3600

def sh(*a, check=False):
    return subprocess.run(a, capture_output=True, text=True, check=check)

def save_state():
    if sh("git", "status", "--porcelain", "state.json").stdout.strip():
        sh("git", "add", "state.json")
        sh("git", "commit", "-m", "update state")
        for _ in range(3):
            sh("git", "pull", "--rebase", "--autostash")
            if sh("git", "push").returncode == 0:
                break

while time.time() < END:
    sh("git", "pull", "--rebase", "--autostash")
    r = sh("python3", "bot.py")
    if r.returncode:
        print((r.stderr or "")[-400:], flush=True)
    save_state()
    time.sleep(60)

sh("gh", "workflow", "run", "jarvis.yml")
