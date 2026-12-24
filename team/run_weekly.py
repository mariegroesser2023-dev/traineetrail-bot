import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from team.core import Team
from team.agents import Analyst, Scriptwriter
Team([Scriptwriter(), Analyst()], log="team/log.jsonl").run("weekly")
