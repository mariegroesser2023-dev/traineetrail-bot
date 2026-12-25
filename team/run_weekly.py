import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from team.core import Team
from team.agents import Analyst, Scriptwriter, TrendScout, FeedbackReader, SeriesPlanner, CommentHelper
Team([FeedbackReader(), TrendScout(), SeriesPlanner(), Scriptwriter(), Analyst(), CommentHelper()], log="team/log.jsonl").run("weekly")
