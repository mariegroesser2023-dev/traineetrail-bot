import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from pathlib import Path
from team.reviewers import StoryReviewer, ScrollWatcher
ROOT = Path(__file__).resolve().parent.parent; inbox = ROOT/"team"/"inbox"; inbox.mkdir(exist_ok=True)
def write(name, title, found):
    p = inbox/name
    if found: p.write_text(f"TASK: {title}\n" + "\n".join("- " + x for x in found) + "\n")
    elif p.exists(): p.unlink()
a = StoryReviewer().run(None, {}).data["found"]; b = ScrollWatcher().run(None, {}).data["found"]
write("review_findings.md", "fix these stories so they make sense (rewrite the text, re-render only that video)", a)
write("scroll_risks.md", "these videos have moments where people scroll away: tighten them (shorter scenes, more movement, cut after the payoff)", b)
print("STORY REVIEW:", *(a or ["all stories make sense"]), sep="\n- "); print("SCROLL WATCH:", *(b or ["no scroll risks found"]), sep="\n- ")
