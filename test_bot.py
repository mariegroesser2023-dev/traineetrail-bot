"""Runs the bot against fake Telegram and Instagram: nothing leaves this computer."""
import json, os, shutil, tempfile
from pathlib import Path
import bot; bot.HOLD_FORMATS = set()
tmp = Path(tempfile.mkdtemp()); (tmp/"queue").mkdir()
(tmp/"queue/a.mp4").write_bytes(b"one"); (tmp/"queue/b.mp4").write_bytes(b"two")
bot.ROOT, bot.STATE = tmp, tmp/"state.json"
os.environ.update(TELEGRAM_CHAT_ID="7", GITHUB_REPOSITORY="me/repo", IG_TOKEN="t"); os.environ.pop("GITHUB_ACTIONS", None)
bot.git = lambda *a: "abc123"
taps, sent, published = [], [], []
def tg(method, **p):
    if method == "getUpdates": out = list(taps); taps.clear(); return out
    sent.append((method, p)); return {}
def ig(path, post=False, **p):
    if path == "me/media": return {"id": "box"}
    if path == "box": return {"status_code": "FINISHED"}
    if path == "me/media_publish": published.append(p); return {"id": "m1"}
    return {"data": [{"name": "views", "values": [{"value": 5}]}]}
bot.tg, bot.ig = tg, ig; bot.slot_open = lambda now, times: True   # the test must not depend on the time of day
load = lambda: json.loads(bot.STATE.read_text())
def tap(i, chat, what, name):
    d = next(k for k, v in load()["videos"].items() if v["name"] == name)
    taps.append({"update_id": i, "callback_query": {"id": "x", "data": f"{what}:{d}", "message": {"chat": {"id": chat}}}})
bot.run(); assert sum(m == "sendVideo" for m, _ in sent) == 2 and not published, "nothing posts without approval"
tap(1, 999, "ok", "a.mp4"); bot.run(); assert not published, "strangers cannot approve"
tap(2, 7, "no", "b.mp4"); tap(3, 7, "ok", "a.mp4"); bot.run(); assert len(published) == 1, "approved video posts once"
bot.run(); assert len(published) == 1, "no double posting"
assert "a.mp4,5" in (tmp/"stats.csv").read_text()
assert sum(m == "sendVideo" for m, _ in sent) == 2, "videos are only sent once"
shutil.rmtree(tmp); print("ALL CHECKS PASSED")
