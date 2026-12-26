import sys, os, json, time; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from pathlib import Path
from team.agents import BugHunter
ROOT = Path(__file__).resolve().parent.parent
r = BugHunter().run(None, {}); found = r.data["found"]; print("\n".join(found) or "no bugs found")
(ROOT/"team"/"inbox").mkdir(exist_ok=True)
p = ROOT/"team"/"inbox"/"bugs_found.md"
if found:
    p.write_text("# Bugs found by the Bug Hunter\n" + "\n".join("- " + x for x in found) + "\n")
    bs = ROOT/"team"/"bug_state.json"; s = json.loads(bs.read_text()) if bs.exists() else {}
    msg = "\n".join(found)
    if os.environ.get("TELEGRAM_TOKEN") and (s.get("told") != msg or time.time() - s.get("at", 0) > 24*3600):
        import bot
        bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text="🐞 Bug Hunter found " + str(len(found)) + " thing(s):\n" + "\n".join("- " + x for x in found[:6]) + "\n\n➡ Write 'fix it' to Claude in the chat.")
        bs.write_text(json.dumps({"told": msg, "at": time.time()}))
elif p.exists(): p.unlink()
