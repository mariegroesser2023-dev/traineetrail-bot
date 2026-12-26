"""Ideas meeting: the creator agents sit together, check the queue and numbers, and bring new ideas (hook patterns come from the downloaded skills)."""
import sys, os, json, random, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from team.agents import Countdown, HookTester
bank = json.loads((ROOT/"team"/"ideas_bank.json").read_text())
st = json.loads((ROOT/"state.json").read_text())
used = " ".join(p.stem for p in (ROOT/"stories").glob("*.json")).lower()
random.seed(dt.date.today().toordinal())
cd = Countdown().run(st, {})
fb = (ROOT/"team"/"feedback.md").read_text() if (ROOT/"team"/"feedback.md").exists() else "(no numbers yet)"
ideas = []; tries = 0
while len(ideas) < 8 and tries < 200:
    tries += 1; t = random.choice(bank["topics"]); f = random.choice(bank["formats"]); h = random.choice(bank["hooks"]).replace("{x}", t); feat = random.choice(bank["features"])
    if t.split()[0] in used or any(t in i for i in ideas): continue
    ideas.append(f"{f.upper()} | topic: {t} | app link: {feat}")
txt = ["# Ideas meeting " + str(dt.date.today()), "", "Queue: " + cd.notes[0], "", "What the numbers say:", fb, "", "Ideas (rules: real app features only, no invented results, one idea per video, a line must make real-life sense):"] + [f"{i+1}. {x}" for i, x in enumerate(ideas)]
(ROOT/"team"/"meeting.md").write_text("\n".join(txt) + "\n")
(ROOT/"team"/"inbox"/"meeting_ideas.md").write_text("TASK: pick the best ideas from team/meeting.md, write the stories (check every line makes sense), render them.\n")
if os.environ.get("TELEGRAM_TOKEN"):
    import bot
    bot.tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text="💡 Ideas meeting\n" + "\n".join(f"{i+1}. {x.split(' | ')[0].title()}: {x.split(' | ')[1][7:]} (app: {x.split(' | ')[2][10:]})" for i, x in enumerate(ideas[:6])) + "\n\n➡ Tell Claude in the chat: 'make 1, 3 and 4' (or 'make all').")
print("\n".join(txt))
