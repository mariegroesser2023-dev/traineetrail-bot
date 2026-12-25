import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from team.agents import Guardian
r = Guardian().run(None, {}); print(r.notes)
