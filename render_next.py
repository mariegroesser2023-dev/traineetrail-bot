#!/usr/bin/env python3
"""Render the next stories from stories/ into queue/. Usage: render_next.py [count] [story-id]"""
import json, os, subprocess, sys, glob
from pathlib import Path
ROOT = Path(__file__).resolve().parent
done_file = ROOT / "rendered.json"
done = json.loads(done_file.read_text()) if done_file.exists() else []
count = int(sys.argv[1]) if len(sys.argv) > 1 else 2
only = sys.argv[2] if len(sys.argv) > 2 else None
def fmt(p):
    return json.loads(p.read_text()).get("format", "abc")
def pick(count):
    """Next stories in order, but never two of the same format in a row."""
    paths = {p.stem: p for p in (ROOT / "stories").glob("*.json")}
    last = fmt(paths[done[-1]]) if done and done[-1] in paths else None
    left = [paths[k] for k in sorted(paths) if k not in done]
    chosen = []
    while left and len(chosen) < count:
        nxt = next((p for p in left if fmt(p) != last), left[0])
        chosen.append(nxt); left.remove(nxt); last = fmt(nxt)
    return chosen
todo = [ROOT / "stories" / (o.strip() + ".json") for o in only.split(",")] if only else pick(count)
for p in todo:
    story = json.loads(p.read_text())
    env = dict(os.environ, STORY=str(p), OUTDIR=str(ROOT / "queue"), MAXCH=os.environ.get("MAXCH", "999"), KOKORO_DIR=os.environ.get("KOKORO_DIR", "/tmp/kokoro"))
    subprocess.run([sys.executable, "build.py", "all"], cwd=ROOT / "video_maker", env=env, check=True)
    cap = story.get("caption", story["hook"]).strip()
    (ROOT / "queue" / f"{story['id']}.txt").write_text(
        f"{cap}\nTraineeTrail is a new training app for singing, dancing and rapping, coming soon.\n#singing #audition #dance #rap\n")
    (ROOT / "queue" / f"{story['id']}.fmt").write_text(story.get("format", "abc"))
    for f in glob.glob(str(ROOT / "video_maker" / f"{story['id']}_*")): os.remove(f)
    if p.stem in done: done.remove(p.stem)
    done.append(p.stem)
    done_file.write_text(json.dumps(done, indent=1))
    print("rendered", story["id"], flush=True)
    if os.environ.get("GITHUB_ACTIONS"):  # save each video as soon as it is ready
        for c in (["git", "config", "user.name", "jarvis"], ["git", "config", "user.email", "jarvis@users.noreply.github.com"], ["git", "add", "queue", "rendered.json"],
                  ["git", "commit", "-m", "render " + story["id"]], ["git", "pull", "--rebase", "--autostash"], ["git", "push"]):
            subprocess.run(c, cwd=ROOT)
print("left in stories:", len([q for q in (ROOT / "stories").glob("*.json") if q.stem not in done]))
