#!/usr/bin/env python3
"""Render the next stories from stories/ into queue/. Usage: render_next.py [count] [story-id]"""
import json, os, subprocess, sys, glob
from pathlib import Path
ROOT = Path(__file__).resolve().parent
done_file = ROOT / "rendered.json"
done = json.loads(done_file.read_text()) if done_file.exists() else []
count = int(sys.argv[1]) if len(sys.argv) > 1 else 2
only = sys.argv[2] if len(sys.argv) > 2 else None
todo = [p for p in sorted((ROOT / "stories").glob("*.json")) if (p.stem == only if only else p.stem not in done)][:count]
for p in todo:
    story = json.loads(p.read_text())
    env = dict(os.environ, STORY=str(p), OUTDIR=str(ROOT / "queue"), MAXCH=os.environ.get("MAXCH", "999"), KOKORO_DIR=os.environ.get("KOKORO_DIR", "/tmp/kokoro"))
    subprocess.run([sys.executable, "build.py", "all"], cwd=ROOT / "video_maker", env=env, check=True)
    cap = story.get("caption", story["hook"]).strip()
    (ROOT / "queue" / f"{story['id']}.txt").write_text(
        f"{cap}\nTraineeTrail is a new training app for singing, dancing and rapping, coming soon.\n#singing #audition #dance #rap\n")
    for f in glob.glob(str(ROOT / "video_maker" / f"{story['id']}_*")): os.remove(f)
    if p.stem not in done: done.append(p.stem)
    done_file.write_text(json.dumps(done, indent=1))
    print("rendered", story["id"], flush=True)
print("left in stories:", len([q for q in (ROOT / "stories").glob("*.json") if q.stem not in done]))
