import sys, os, time, json; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from pathlib import Path
from team.agents import Boss
ROOT = Path(__file__).resolve().parent.parent
def tell(t):
    if os.environ.get("TELEGRAM_TOKEN"):
        import bot; bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text=t)
try:
    r = Boss().run(None, {}); print(r.data.get("text") or r.notes)
    fixed = r.data.get("fixed") or []
    if fixed:   # fixes are written down quietly; the Secretary mentions them in the morning
        with open(ROOT/"team"/"boss_fixed.log", "a") as f:
            for x in fixed: f.write(json.dumps({"t": time.time(), "what": x}) + "\n")
    bs = ROOT/"team"/"boss_state.json"; bstate = json.loads(bs.read_text()) if bs.exists() else {}
    msg = "\n".join(r.data.get("problems") or [])
    if msg and (bstate.get("told") != msg or time.time() - bstate.get("told_at", 0) > 12*3600):   # same problem: remind only every 12 h
        bstate.update(told=msg, told_at=time.time()); bs.write_text(json.dumps(bstate))
        tell("👔 Boss: I need you.\n" + "\n".join("- " + p for p in r.data["problems"]) + "\n\n➡ Write 'fix it' to Claude in the chat.")
    if not msg and bstate.get("told"): bstate.pop("told"); bs.write_text(json.dumps(bstate))
except Exception as e:
    print("BOSS CRASHED", e); tell("👔 The Boss itself crashed: " + str(e)[:150] + "\n➡ Write 'fix it' to Claude in the chat."); raise
