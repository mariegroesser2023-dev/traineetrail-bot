import sys, os; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from team.agents import Boss
r = Boss().run(None, {}); print(r.data.get("text") or r.notes)
if (r.data.get("problems") or r.data.get("fixed")) and os.environ.get("TELEGRAM_TOKEN"):
    import bot; bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text="👔 Boss report\n" + r.data["text"] + ("\n\n➡ Write 'fix it' to Claude in the chat and it will be solved." if r.data.get("problems") else ""))
