import sys, os; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from team.core import Team
from team.agents import Analyst, Scriptwriter, TrendScout, FeedbackReader, SeriesPlanner, CommentHelper, Summarizer
Team([FeedbackReader(), TrendScout(), SeriesPlanner(), Scriptwriter(), Analyst(), CommentHelper()], log="team/log.jsonl").run("weekly")
r = Summarizer().run(None, {})
print(r.data["text"])
if os.environ.get("TELEGRAM_TOKEN"):
    import bot; bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text=r.data["text"])
