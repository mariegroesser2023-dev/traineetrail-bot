#!/usr/bin/env python3
"""Mini Jarvis: send each video to Telegram, post to Instagram only after Approve."""
import re, hashlib, json, os, subprocess, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state.json"
GRAPH = "https://graph.instagram.com"
MAX_PER_DAY = 2
import datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Berlin")
# Public holidays (Germany, nationwide) and school vacations (approximate, they differ by state): people sleep in and are online later
HOLIDAYS = {dt.date.fromisoformat(d) for d in (
    "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01", "2027-01-06", "2027-03-26", "2027-03-28", "2027-03-29",
    "2027-05-01", "2027-05-06", "2027-05-16", "2027-05-17", "2027-10-03", "2027-12-24", "2027-12-25", "2027-12-26", "2027-12-31")}
VACATIONS = [(dt.date(2026, 12, 21), dt.date(2027, 1, 8)), (dt.date(2027, 3, 29), dt.date(2027, 4, 9)),
             (dt.date(2027, 7, 1), dt.date(2027, 8, 31)), (dt.date(2027, 10, 18), dt.date(2027, 10, 29)), (dt.date(2027, 12, 22), dt.date(2028, 1, 7))]

def is_school_day(day):
    return day.weekday() < 5 and day not in HOLIDAYS and not any(a <= day <= b for a, b in VACATIONS)

def slot_hours(day):
    """Berlin hour of the daily test video. The user posts 2 a day: the Annie episode (see annie_hour) and this one. 17:00 on school days, 12:00 on public holidays, else 18:00."""
    return (17,) if is_school_day(day) else (12,) if day in HOLIDAYS else (18,)

def annie_hour(day):
    return 8 if is_school_day(day) else 9

TYPE_NAMES = {"meme": "funny story", "challenge": "challenge", "rhyme": "rap challenge", "abc": "quiz A/B/C", "learn": "learn a style", "callout": "problem story", "myth": "myth", "tip": "tip"}

HOLD_NAMES = ("40_rhyme_xmas",)    # seasonal videos that are out of date: never sent (unless you say "send NN")
YT_FORMATS = ("tip", "myth", "learn", "callout")   # these go to YouTube (people search there); Instagram gets challenges, Annie, memes, ABC
HOLD_FORMATS = set()             # story-quiz videos: not sent for now
CHALLENGE = ("challenge", "rhyme")

def slot_open(now, times):
    """True if a posting slot has passed and nothing was posted since it."""
    if os.environ.get("JARVIS_ANYTIME"):
        return True
    local = dt.datetime.fromtimestamp(now, TZ)
    passed = []
    for back in (0, 1):
        day = local.date() - dt.timedelta(days=back)
        passed += [dt.datetime(day.year, day.month, day.day, h, tzinfo=TZ) for h in slot_hours(day)]
    last = max(p for p in passed if p <= local)
    if (local - last).total_seconds() > 3 * 3600: return False   # a missed slot is only caught up within 3 hours (no midnight messages)
    return not any(t >= last.timestamp() for t in times)

def posted_today(now, times):
    midnight = dt.datetime.fromtimestamp(now, TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    return sum(t >= midnight for t in times)

def http(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        # never print the URL: it contains a key
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from None

def tg(method, **params):
    params = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}   # Telegram wants buttons as JSON text, not a Python dict
    return http(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/{method}", params)["result"]

def tg_upload_video(path, caption, markup):
    """Fallback: send the file itself (no CDN needed)."""
    import uuid
    b = uuid.uuid4().hex; parts = []
    for k, v in (("chat_id", os.environ["TELEGRAM_CHAT_ID"]), ("caption", caption), ("reply_markup", markup), ("supports_streaming", "true")):
        if v is None: continue
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="video"; filename="v.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode())
    parts += [Path(path).read_bytes(), f"\r\n--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendVideo", b"".join(parts), {"Content-Type": "multipart/form-data; boundary=" + b})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from None

def ig(path, post=False, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    url = f"{GRAPH}/{path}"
    return http(url, params) if post else http(url + "?" + urllib.parse.urlencode(params))

def say(text):
    tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text=text)

def gallery_items(state):
    waiting = [v for v in state["videos"].values() if v["status"] in ("waiting", "approved") and not v["name"].startswith(HOLD_NAMES)]
    order = {n: i for i, n in enumerate(state.get("plan", []))}
    waiting.sort(key=lambda v: (order.get(v["name"], 999), v["name"]))
    return waiting, order

def hook_of(v):
    try: return json.load(open(ROOT / "stories" / (v["name"][:-4] + ".json"))).get("hook", "")
    except Exception: return ""

def gallery_watch(state, page):
    """Send the 8 videos of one gallery page so you can WATCH them before choosing (no posting, no buttons)."""
    waiting, _ = gallery_items(state)
    vids = waiting[page * 8:(page + 1) * 8]
    cap = lambda v: (v["name"][:2] + " · " + hook_of(v))[:200]
    media = [{"type": "video", "media": v["url"], "caption": cap(v), "supports_streaming": True} for v in vids]
    try:
        for i in range(0, len(media), 4):   # albums of 4 stay small and reliable
            tg("sendMediaGroup", chat_id=os.environ["TELEGRAM_CHAT_ID"], media=json.dumps(media[i:i + 4]))
    except RuntimeError:
        for v in vids:   # fallback: upload the files themselves
            try: tg_upload_video(ROOT / "queue" / v["name"], cap(v), "")
            except RuntimeError: say("Could not send video " + v["name"][:2])
    say("That was page " + str(page + 1) + ". To get one with its caption and buttons, tap it in 'menu' or write: send " + (vids[0]["name"][:2] if vids else "NN"))

def review_batch(state, n=5):
    """Review mode: send the next videos one by one, each with Good / Fix buttons, so you can go through ALL waiting videos quickly."""
    q = state.get("review_queue", [])
    chat_ = os.environ["TELEGRAM_CHAT_ID"]
    sent = 0
    while q and sent < n:
        dig = q.pop(0); v = state["videos"].get(dig)
        if not v or v["status"] not in ("waiting", "approved") or v.get("reviewed"): continue
        cap = ("🔎 " + v["name"][:2] + " · " + hook_of(v) + "\n" + (v.get("format") or ""))[:900]
        mk = json.dumps({"inline_keyboard": [[{"text": "✅ Good", "callback_data": "rv:ok:" + dig}, {"text": "✏️ Needs a fix", "callback_data": "rv:fx:" + dig}]]})
        try: tg("sendVideo", chat_id=chat_, video=v["url"], caption=cap, reply_markup=mk)
        except Exception: tg_upload_video(ROOT / "queue" / v["name"], cap, mk)
        sent += 1
    left = len([d for d in q if d in state["videos"] and state["videos"][d]["status"] in ("waiting", "approved") and not state["videos"][d].get("reviewed")])
    if left: tg("sendMessage", chat_id=chat_, text=str(left) + " videos left to review.", reply_markup=json.dumps({"inline_keyboard": [[{"text": "▶ Next 5", "callback_data": "rv:more"}]]}))
    else: tg("sendMessage", chat_id=chat_, text="🎉 That was all of them. Videos marked ✅ are good; the ones you flagged go back to Claude to be fixed.")

def review_start(state):
    waiting, _ = gallery_items(state)
    state["review_queue"] = [d for d, v in state["videos"].items() if v in waiting and not v.get("reviewed")]
    order = {v["name"]: i for i, v in enumerate(waiting)}
    state["review_queue"].sort(key=lambda d: order.get(state["videos"][d]["name"], 999))
    if not state["review_queue"]:
        say("Nothing to review: every waiting video is already marked good."); return
    say("Review mode: " + str(len(state["review_queue"])) + " videos. For each one tap ✅ Good or ✏️ Needs a fix. Only that video is affected.")
    review_batch(state)

def gallery(state, page=0):
    """Menu of the waiting videos, in the order they will go out (plan first). Tap one to get it right now."""
    waiting, order = gallery_items(state)
    size = 8; tot = max(1, (len(waiting) + size - 1) // size); page = max(0, min(page, tot - 1))
    rows = []
    for v in waiting[page * size:(page + 1) * size]:
        hook = ""
        try: hook = json.load(open(ROOT / "stories" / (v["name"][:-4] + ".json"))).get("hook", "")
        except Exception: pass
        rows.append([{"text": ("⭐ " if v["name"] in order else "") + v["name"][:2] + " · " + (v.get("format") or "") [:5] + " · " + (hook or v["name"][3:-4].replace("_", " "))[:34], "callback_data": "gs:" + v["name"][:2]}])
    nav = []
    if page > 0: nav.append({"text": "◀ Back", "callback_data": "gm:" + str(page - 1)})
    if page < tot - 1: nav.append({"text": "More ▶", "callback_data": "gm:" + str(page + 1)})
    rows.append([{"text": "▶ Watch these " + str(len(waiting[page * size:(page + 1) * size])) + " videos here", "callback_data": "gv:" + str(page)}])
    if nav: rows.append(nav)
    return ("🎬 Videos ready (" + str(len(waiting)) + "). ⭐ = next in the plan, in order. Tap ▶ to WATCH this page, then tap a title to get that one with caption and buttons. Page " + str(page + 1) + "/" + str(tot)), {"inline_keyboard": rows}

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()

def save(state):
    STATE.write_text(json.dumps(state, indent=1))
    if os.environ.get("GITHUB_ACTIONS"):
        git("add", "state.json")
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
            git("commit", "-m", "update state")
            git("pull", "--rebase")
            git("push")

def video_url(commit, name):
    # pinned to one commit, so what you approved is exactly what gets posted
    return f"https://cdn.jsdelivr.net/gh/{os.environ['GITHUB_REPOSITORY']}@{commit}/queue/{urllib.parse.quote(name)}"

def vset(v):
    f = ROOT / "stories" / (v["name"][:-4] + ".json")
    try:
        return json.loads(f.read_text()).get("set", "stage")
    except Exception:
        return "stage"

def send_new(state):
    current = {hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in (ROOT / "queue").glob("*.mp4")}
    for d, v in state["videos"].items():  # a video that was made again replaces the old version
        if d not in current and v["status"] in ("waiting", "approved"):
            v["status"] = "skipped"
    manual = not os.environ.get("IG_TOKEN")
    commit = git("rev-parse", "HEAD")
    for video in sorted((ROOT / "queue").glob("*.mp4")):
        digest = hashlib.sha256(video.read_bytes()).hexdigest()[:16]
        if digest in state["videos"]:
            continue
        note = video.with_suffix(".txt")
        caption = note.read_text().strip() if note.exists() else ""
        url = video_url(commit, video.name)
        if any(v["name"] == video.name and v["status"] == "posted" and v.get("confirmed") for v in state["videos"].values()):   # you already posted this one: a new render is never sent again by itself
            state["videos"][digest] = {"name": video.name, "url": url, "caption": caption, "status": "skipped", "decided": time.time()}; save(state); continue
        if manual:  # no approval step: the video is simply queued and sent at the next 08:00 / 17:00 slot
            fmt_file = video.with_suffix(".fmt")
            state["videos"][digest] = {"name": video.name, "url": url, "caption": caption, "status": "waiting", "decided": time.time(),
                                       "format": fmt_file.read_text().strip() if fmt_file.exists() else "abc"}
            save(state)
            continue
        buttons = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": "ok:" + digest},
                                        {"text": "❌ Reject", "callback_data": "no:" + digest}]]}
        tg("sendVideo", chat_id=os.environ["TELEGRAM_CHAT_ID"], video=url,
           caption=f"{video.name}\n\nPost caption:\n{caption}"[:1024], reply_markup=json.dumps(buttons))
        fmt_file = video.with_suffix(".fmt")
        state["videos"][digest] = {"name": video.name, "url": url, "caption": caption, "status": "waiting",
                                   "format": fmt_file.read_text().strip() if fmt_file.exists() else "abc"}
        save(state)

def note_to_inbox(video, reason, text=""):
    p = ROOT / "team" / "inbox" / "rejected_videos.md"; p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f: f.write(f"- {video['name']}: {reason} {text}\n")

def read_taps(state):
    chat = os.environ["TELEGRAM_CHAT_ID"]
    for update in tg("getUpdates", offset=state["offset"], timeout=0):
        state["offset"] = update["update_id"] + 1
        msg = update.get("message")
        if msg and str(msg["chat"]["id"]) == chat:
            text = (msg.get("text") or "").strip().lower()
            if text and state.get("await_reason"):   # your one-message reason for a 👎
                v = state["videos"].get(state.pop("await_reason"))
                if v:
                    v["reason"] = "other"; v["reason_text"] = text[:300]; v["status"] = "skipped" if v["status"] == "posted" else v["status"]
                    note_to_inbox(v, "other", text[:300]); say("Thanks, noted for video " + v["name"][:2] + ". Only this video is affected."); continue
            if text and not text.startswith("/"):
                import chat
                cmd = chat.interpret(text, list(state["videos"].values()))
                if cmd: text = cmd
                elif re.fullmatch(r"(hi|hello|hey|hallo|thanks|thank you|danke|good morning|guten morgen)[!. ]*", text): text = "__chat"; say("Hi! 👋 Just write what you need, for example: 'send me the christmas video', 'skip the last one', 'when is the next video?', 'is everything working?' or 'summary'.")
                else: text = "__chat"; say("I didn't understand that. Try: 'send me the christmas video', 'skip the last one', 'what is coming?', 'when is the next video?', 'summary' or 'is everything working?'. For anything else, write it to Claude in the chat and I'll pass it on there.")
            if text.startswith("skip"):  # "skip" = the last video I sent; "skip 07" = that number. A skipped sent video gets replaced right away.
                nums = [w for w in text.split()[1:]]
                vids = list(state["videos"].values())
                if nums:
                    hit = [v for v in vids if v["status"] in ("waiting", "approved", "posted") and any(v["name"].startswith(n.zfill(2)) for n in nums)]
                else:
                    sent = [v for v in vids if v["status"] == "posted" and v.get("posted")]
                    hit = [max(sent, key=lambda v: v["posted"])] if sent else []
                replace = False
                for v in hit:
                    replace = replace or v["status"] == "posted"
                    v["status"] = "skipped"
                    v.pop("posted", None)
                if replace:
                    state["force_send"] = True
                say("Skipped: " + (", ".join(v["name"] for v in hit) or "nothing matched. Send for example: skip 07") + (". A new video is coming in a minute." if replace else ""))
            elif text.startswith(("send ", "next ")):  # "send 40" = send that video now; "next 40" = send it at the next slot
                nn = text.split()[1][:2]
                hit = [v for v in state["videos"].values() if v["name"].startswith(nn) and v["status"] in ("waiting", "approved")]
                if hit:
                    state["pick"] = nn
                    if text.startswith("send"): state["force_send"] = True
                    say(("Sending video " if text.startswith("send") else "Video ") + nn + (" in a minute." if text.startswith("send") else " is next at the next slot."))
                else:
                    say("No waiting video with number " + nn + ". Send 'queue' to see the list.")
            elif text.startswith(("posted", "unposted")):   # "posted 12" / "unposted 12" (no number = the last video I sent)
                nums = re.findall(r"\d+", text)
                hit = [v for v in state["videos"].values() if nums and v["name"].startswith(nums[0].zfill(2)) and v["status"] in ("posted", "waiting", "approved", "unposted", "skipped")]
                video = (hit[-1] if hit else None) if nums else last_sent(state)
                say(mark_posted(state, video, text.startswith("posted")) if video else "Which video? Send for example: posted 12")
            elif text == "send":   # no number: the next planned video, right now
                state["force_send"] = True
                say("Sending the next video in a few seconds.")
            elif text in ("check", "boss", "health"):
                try:
                    from team.agents import Boss
                    say("👔 " + Boss().run(None, {}).data["text"])
                except Exception as e:
                    say("Check failed: " + str(e)[:100])
            elif text.startswith("stats"):  # "stats followers 52 views 1300 likes 40"
                nums = {k: int(v) for k, v in re.findall(r"(followers|views|likes|saves|comments)\D{0,3}(\d+)", text)}
                nums.update({k: int(v) for v, k in re.findall(r"(\d+)\s*(followers|views|likes|saves|comments)", text)})
                if nums:
                    day = str(dt.datetime.now(TZ).date()); acc = state.setdefault("account", [])
                    if acc and acc[-1]["date"] == day: acc[-1].update(nums)
                    else: acc.append({"date": day, **nums})
                    from team.agents import account_line
                    say("Saved. " + account_line(state))
                else: say("Send numbers like this: followers 52 views 1300 likes 40 saves 9")
            elif text.startswith("done") or text in ("launch", "app", "launch list"):
                from team.agents import launch_text, LAUNCH
                nn = [int(x) for x in re.findall(r"\d+", text)]
                if text.startswith("done"):
                    state.setdefault("launch_done", []); state["launch_done"] = sorted(set(state["launch_done"]) | {n for n in nn if any(n == i for i, _, _ in LAUNCH)})
                    say("Nice! 🎉\n\n" + launch_text(state, True))
                else: say("🚀 Getting the app started\n\n" + launch_text(state))
            elif text in ("morning", "today", "secretary"):
                try:
                    from team.agents import Secretary
                    say(Secretary().run(state, {}).data["text"])
                except Exception as e:
                    say("Morning message failed: " + str(e)[:100])
            elif text in ("summary", "sum", "report"):
                try:
                    from team.agents import Summarizer
                    say(Summarizer().run(None, {}).data["text"])
                except Exception as e:
                    say("Summary failed: " + str(e)[:100])
            elif text in ("agenda", "plan", "schedule"):
                today = dt.datetime.now(TZ).date(); lines = []
                for k in range(3):
                    d = today + dt.timedelta(days=k); h = slot_hours(d)
                    lines.append(d.strftime("%a %d.%m.") + ": " + " and ".join(f"{x:02d}:00" for x in h))
                sent = [v["name"][:2] for v in state["videos"].values() if "posted" in v and dt.datetime.fromtimestamp(v["posted"], TZ).date() == today]
                nw = sum(1 for v in state["videos"].values() if v["status"] in ("waiting", "approved") and v.get("format", "abc") not in HOLD_FORMATS and not v["name"].startswith(HOLD_NAMES))
                say("📅 Agenda (Berlin time)\n" + "\n".join(lines) + "\n\nSent today: " + (", ".join(sent) or "none yet") + "\nVideos ready: " + str(nw) + ("\nNext pick: video " + state["pick"] if state.get("pick") else "") + "\n\nCommands: skip, skip 07, send 40, next 40, queue, agenda, summary, check, launch, done 3, stats followers 52 views 1300")
            elif text == "help":
                say("You can just write normally, for example:\n• send me the christmas video\n• skip the last one\n• when is the next video?\n• what is coming?\n• is everything working?\n• give me a summary\n\nShort words also work: skip 07, send 40, next 40, queue, agenda, summary, check, launch, done 3, stats followers 52 views 1300")
            elif text in ("review", "review all", "go through"):
                review_start(state)
            elif text in ("menu", "gallery", "videos", "choose", "show videos"):
                t_, mk_ = gallery(state)
                tg("sendMessage", chat_id=os.environ["TELEGRAM_CHAT_ID"], text=t_, reply_markup=json.dumps(mk_))
            elif text in ("queue", "list"):
                names = sorted(v["name"] for v in state["videos"].values() if v["status"] in ("waiting", "approved"))
                say("Waiting:\n" + "\n".join(names) + "\n\nTo remove one: skip 07")
            continue
        tap = update.get("callback_query")
        if not tap or str(tap["message"]["chat"]["id"]) != chat:
            continue
        data = tap.get("data", "")
        cid = tap["message"]["chat"]["id"]
        if data.startswith("rs:"):   # reason for a 👎: only THIS video is affected, never the whole type
            _, code, digest = data.split(":", 2)
            video = state["videos"].get(digest)
            if video:
                try: tg("editMessageReplyMarkup", chat_id=cid, message_id=tap["message"].get("message_id", 0), reply_markup={"inline_keyboard": []})
                except RuntimeError: pass
                video["liked"] = False
                if code == "o":
                    state["await_reason"] = digest
                    say("Okay, write in one message what is wrong with video " + video["name"][:2] + ". It only affects this video, the type stays.")
                else:
                    reason = {"q": "quality", "c": "content", "b": "boring"}[code]
                    video["reason"] = reason
                    if reason == "quality": video["status"] = "skipped"; msg = "👎 Noted. Video " + video["name"][:2] + " will not come back in the queue."
                    elif reason == "content": video["status"] = "skipped"; msg = "👎 Noted. Video " + video["name"][:2] + " will not come back in the queue."
                    else: msg = "😴 Noted: video " + video["name"][:2] + " was boring. It will not come back in the queue."
                    note_to_inbox(video, reason)
                    say(msg)
        elif data.startswith("rv:"):   # review mode
            kind, _, dig = data[3:].partition(":")
            v = state["videos"].get(dig)
            if kind in ("ok", "fx") and v:
                try: tg("editMessageReplyMarkup", chat_id=cid, message_id=tap["message"].get("message_id", 0), reply_markup={"inline_keyboard": []})
                except RuntimeError: pass
            if kind == "ok" and v:
                v["reviewed"] = True; v["liked"] = True
            elif kind == "fx" and v:
                mk = {"inline_keyboard": [[{"text": "🎞 Picture or sound bad", "callback_data": "rs:q:" + dig}], [{"text": "🧠 Makes no sense / unclear", "callback_data": "rs:c:" + dig}],
                      [{"text": "😴 Boring", "callback_data": "rs:b:" + dig}], [{"text": "✍️ I'll write it", "callback_data": "rs:o:" + dig}]]}
                tg("sendMessage", chat_id=cid, text="What is wrong with video " + v["name"][:2] + "? (only this video)", reply_markup=mk)
            elif kind == "more":
                try: tg("editMessageReplyMarkup", chat_id=cid, message_id=tap["message"].get("message_id", 0), reply_markup={"inline_keyboard": []})
                except RuntimeError: pass
                review_batch(state)
        elif data.startswith("gm:"):   # gallery page
            t_, mk_ = gallery(state, int(data[3:] or 0))
            try: tg("editMessageText", chat_id=cid, message_id=tap["message"].get("message_id", 0), text=t_, reply_markup=json.dumps(mk_))
            except RuntimeError: pass
        elif data.startswith("gv:"):   # gallery: watch this page
            gallery_watch(state, int(data[3:] or 0))
        elif data.startswith("gs:"):   # gallery: send this one now
            nn = data[3:5]
            hit = [v for v in state["videos"].values() if v["name"].startswith(nn) and v["status"] in ("waiting", "approved")]
            if hit:
                state["pick"] = nn; state["force_send"] = True
                say("Sending video " + nn + " in a minute.")
            else:
                say("Video " + nn + " is not waiting any more. Send 'menu' to see the list.")
        elif data.startswith(("pd:", "np:", "nw:")):   # did you really post it?
            answer, _, digest = data.partition(":")
            video = state["videos"].get(digest)
            if video:
                try: tg("editMessageReplyMarkup", chat_id=cid, message_id=tap["message"].get("message_id", 0), reply_markup={"inline_keyboard": [[{"text": "✅ Posted" if answer == "pd" else "❌ Not posted", "callback_data": "x:" + digest}]]})
                except RuntimeError: pass
                say(mark_posted(state, video, answer == "pd"))
                if answer == "nw": state["force_send"] = True; say("Sending you a different video in a minute.")
        else:
          answer, _, digest = data.partition(":")
          video = state["videos"].get(digest)
          if video and answer in ("ok", "no"):
            if video["status"] == "posted":  # already sent to you: this is just feedback, nothing is deleted
                video["liked"] = answer == "ok"
                if answer == "ok": note = "👍 Noted, thanks!"
                else:
                    note = "👎 What was wrong with it? (Only this video is affected, the type stays.)"
                    mk = {"inline_keyboard": [[{"text": "🎞 Picture or sound bad", "callback_data": "rs:q:" + digest}], [{"text": "🧠 Makes no sense / unclear", "callback_data": "rs:c:" + digest}],
                          [{"text": "😴 Boring", "callback_data": "rs:b:" + digest}], [{"text": "✍️ I'll write it", "callback_data": "rs:o:" + digest}]]}
                    tg("sendMessage", chat_id=cid, text=note, reply_markup=mk); note = None
            else:
                video["status"] = "approved" if answer == "ok" else "skipped"
                video["decided"] = time.time()
                note = ("👍 Kept: " if answer == "ok" else "⏭ Skipped, I won't send it: ") + video["name"]
            try:
                tg("editMessageReplyMarkup", chat_id=cid, message_id=tap["message"].get("message_id", 0), reply_markup={"inline_keyboard": []})
            except RuntimeError:
                pass
            if note: tg("sendMessage", chat_id=cid, text=note)
        try:
            tg("answerCallbackQuery", callback_query_id=tap["id"])
        except RuntimeError:
            pass  # old taps can't be answered any more, the decision still counts
    save(state)

def choose(ready, posted):
    """Which waiting video goes next: other format AND other location than the last one, a challenge in every 3rd video."""
    last = posted[-1] if posted else None
    fresh = [v for v in ready if not last or (v.get("format", "abc") != last.get("format", "abc") and vset(v) != vset(last))]
    different = [v for v in ready if not last or v.get("format", "abc") != last.get("format", "abc")]
    other_place = [v for v in ready if not last or vset(v) != vset(last)]
    pool = fresh or different or other_place or ready
    if len(posted) >= 1 and posted[-1].get("format") not in CHALLENGE:   # numbers Dec 27: challenges get ~15x the views, so every 2nd video is one
        pool = [v for v in pool if v.get("format") in CHALLENGE] or pool
    return pool[0]


def yt_title(video):
    h = re.sub(r"\s+", " ", video.get("hook", "") or video["name"][3:-4].replace("_", " ")).strip()
    return (h[:88] + " #Shorts")[:100]

def send_youtube(state):
    """Once a day, at the same time as the Instagram video: a different video (tip/myth/learn/callout) with a YouTube title and description."""
    today = str(dt.datetime.now(TZ).date())
    if state.get("yt_day") == today: return
    pool = sorted((v for v in state["videos"].values() if v["status"] == "waiting" and v.get("format") in YT_FORMATS and not v["name"].startswith(HOLD_NAMES) and v["name"] not in state.get("plan", [])), key=lambda v: (not v.get("reviewed"), v.get("decided", 0), v["name"]))
    if not pool: return
    video = pool[0]
    cap = ("▶️ YOUTUBE VIDEO " + video["name"][:2] + " (post it on YouTube Shorts at the same time)\n\nTitle:\n" + yt_title(video) + "\n\nDescription:\n" + video["caption"].split("\n")[0] + "\nTraineeTrail: a training app for singing, dancing and rapping. Coming soon.\n#Shorts #singing #rap #dance")[:1024]
    try: tg("sendVideo", chat_id=os.environ["TELEGRAM_CHAT_ID"], video=video["url"], caption=cap)
    except Exception as e:
        print("link send failed, uploading the file:", e, flush=True); tg_upload_video(ROOT / "queue" / video["name"], cap, None)
    video.update(status="yt_sent", yt_sent=time.time()); state["yt_day"] = today; save(state)

def post_next(state):
    now = time.time()
    times = [v.get("posted") or v["slot_used"] for v in state["videos"].values() if ("posted" in v or "slot_used" in v) and not v.get("extra")]   # videos you asked for yourself do not use up a slot
    force = state.pop("force_send", False)
    if not force and not state.get("pick") and dt.datetime.now(TZ).hour >= 17:   # safety net: by 17:00 at least one video must have reached you today
        _t0 = dt.datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        if not any(v.get("posted", 0) >= _t0 for v in state["videos"].values()): force = True
    if not force and not state.get("pick") and dt.datetime.now(TZ).hour >= annie_hour(dt.datetime.now(TZ).date()):   # Annie series: one new episode EVERY day, independent of the posting slot
        today0 = dt.datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        if not any("annie" in v["name"] and v.get("posted", 0) >= today0 for v in state["videos"].values()):
            annie = sorted((v["name"] for v in state["videos"].values() if "annie" in v["name"] and v["status"] in ("waiting", "approved")))
            if annie: state["pick"] = annie[0][:2]; force = True
            if len(annie) == 1: say("👱‍♀️ This is the last finished Annie episode. Write to Claude: 'more Annie'.")
    if not force and (not slot_open(now, times) or posted_today(now, times) >= len(slot_hours(dt.datetime.fromtimestamp(now, TZ).date()))) or (os.environ.get("JARVIS_ANYTIME") and times and now - max(times) < 5 * 3600):
        return
    ok_status = ("approved", "waiting") if not os.environ.get("IG_TOKEN") else ("approved",)
    ready = sorted((v for v in state["videos"].values() if v["status"] in ok_status), key=lambda v: (v.get("decided", 0), v["name"]))
    pk = state.get("pick"); ready = [v for v in ready if (v.get("format", "abc") not in HOLD_FORMATS and not v["name"].startswith(HOLD_NAMES)) or (pk and v["name"].startswith(pk))]  # weaker formats stay on hold
    ready = [v for v in ready if v.get("format") not in YT_FORMATS or (pk and v["name"].startswith(pk))] or ready   # tips/myths/learn/callouts are for YouTube
    if not ready:
        return
    ready.sort(key=lambda v: not v.get("reviewed"))   # videos you marked ✅ Good go first
    video = choose(ready, sorted((v for v in state["videos"].values() if "posted" in v), key=lambda v: v["posted"]))
    if not pk:   # the loaded plan comes first, in order; a video that is not rendered yet keeps its place
        for nm in list(state.get("plan", [])):
            hit = [v for v in state["videos"].values() if v["name"] == nm and v["status"] in ok_status]
            if hit: state["plan"].remove(nm); video = hit[0]; break
    pick = state.pop("pick", None)
    if pick:
        chosen = [v for v in state["videos"].values() if v["name"].startswith(pick) and v["status"] in ("waiting", "approved")]
        if chosen: video = chosen[0]
    if not os.environ.get("IG_TOKEN"):  # manual mode: send it to you to post by hand
        digest = next(d for d, v in state["videos"].items() if v is video)
        cap = ("🎬 VIDEO " + video["name"][:2] + "  ⏰ Time to post!\n🧪 Type: " + ("Annie" if "annie" in video["name"] else TYPE_NAMES.get(video.get("format"), "video")) + "\n\n" + video["caption"] + "\n\n📌 Pin this as your first comment:\n" + first_comment(video))[:1024]
        mk = json.dumps({"inline_keyboard": [[{"text": "👍 Good video", "callback_data": "ok:" + digest}, {"text": "👎 Bad video", "callback_data": "no:" + digest}],
                                           [{"text": "✅ I posted it", "callback_data": "pd:" + digest}, {"text": "❌ Didn't post it", "callback_data": "np:" + digest}],
                                           [{"text": "🔄 Didn't post, send another video", "callback_data": "nw:" + digest}]]})
        try:
            tg("sendVideo", chat_id=os.environ["TELEGRAM_CHAT_ID"], video=video["url"], caption=cap, reply_markup=mk)
        except Exception as e:
            print("link send failed, uploading the file:", e, flush=True)
            tg_upload_video(ROOT / "queue" / video["name"], cap, mk)
        video.update(status="posted", posted=time.time())
        if force: video["extra"] = True
        save(state)
        if not force:
            try: send_youtube(state)
            except Exception as e: print("youtube send failed:", e, flush=True)
        if len(ready) <= 5:
            say(f"⚠️ Only {len(ready) - 1} videos left in the queue. Message Claude: 'make a new batch'.")
        return
    video["status"] = "posting"  # saved first, so a crash can never post it twice
    save(state)
    try:
        box = ig("me/media", post=True, media_type="REELS", video_url=video["url"], caption=video["caption"])["id"]
        for _ in range(40):
            status = ig(box, fields="status_code")["status_code"]
            if status != "IN_PROGRESS":
                break
            time.sleep(10)
        if status != "FINISHED":
            raise RuntimeError("Instagram could not process the video: " + status)
        video["media_id"] = ig("me/media_publish", post=True, creation_id=box)["id"]
    except Exception as e:
        video["status"] = "failed"
        save(state)
        say(f"{video['name']} failed. Check Instagram before trying again.\n{e}")
        return
    video.update(status="posted", posted=time.time())
    save(state)
    say(f"Posted: {video['name']}")

def collect_stats(state):
    rows = ["video,views,likes,comments,shares,saved"]
    for v in state["videos"].values():
        if "media_id" not in v:
            continue
        try:
            data = ig(v["media_id"] + "/insights", metric="views,likes,comments,shares,saved")["data"]
        except RuntimeError as e:
            print("stats not available:", e)
            continue
        got = {m["name"]: m["values"][0]["value"] for m in data}
        rows.append(",".join([v["name"]] + [str(got.get(k, "")) for k in rows[0].split(",")[1:]]))
    (ROOT / "stats.csv").write_text("\n".join(rows) + "\n")
    if os.environ.get("GITHUB_ACTIONS"):
        git("add", "stats.csv")
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
            git("commit", "-m", "update stats"); git("pull", "--rebase"); git("push")

def run():
    state = json.loads(STATE.read_text()) if STATE.exists() else {"offset": 0, "videos": {}}
    for step in (read_taps, send_new, post_next, collect_stats, morning):   # one failing step must never block the others or make a button tap repeat forever
        try: step(state)
        except Exception as e: print("step", step.__name__, "failed:", repr(e)[:300], flush=True)
    save(state)

POLLS = {  # a question for the comments (Umfrage). Jarvis shows it under every video: pin it as the first comment
    "challenge": ["Poll: how long did you hold it? Comment 5, 10 or 15+ seconds 👇", "Poll: easy or hard? Comment EASY or HARD 👇", "Poll: which note should we hold next? Comment LOW or HIGH 👇"],
    "rhyme": ["Poll: which rhyme word was the hardest? Comment it 👇", "Your turn: comment your best line with the last word 👇", "Poll: want a harder rap next time? Comment YES or NO 👇"],
    "myth": ["Poll: did you believe this one? Comment YES or NO 👇", "Poll: which myth should we bust next? Comment it 👇"],
    "meme": ["Tag the friend who does this 👇", "Poll: is this you? Comment ME or NOT ME 👇", "Poll: which one are you? Comment YES or NO 👇"],
    "tip": ["Poll: do you already do this? Comment YES or NO 👇", "Poll: want more tips like this? Comment YES 👇"],
    "callout": ["Poll: is this you? Comment YES or NO 👇", "Poll: what's your biggest fear before an audition? Comment it 👇"],
    "learn": ["Poll: your favourite genre? Comment R&B, HIPHOP or KPOP 👇", "Poll: which genre should we show next? Comment it 👇"],
    "abc": ["Poll: A, B or C? Comment your letter 👇 The answer is in the video!", "Poll: what would YOU do? Comment A, B or C 👇", "Poll: would you try this? Comment A, B or C 👇"],
}
def first_comment(video):
    opts = POLLS.get(video.get("format", "abc"), POLLS["abc"]); return opts[sum(map(ord, video["name"])) % len(opts)]

def mark_posted(state, video, did):
    """You tell Jarvis whether you really posted a video. Not posted = it goes back to the queue tomorrow and does not count for today."""
    n = video["name"][:2]
    if did:
        video.update(status="posted", confirmed=True); video.setdefault("posted", time.time())
        return f"✅ Video {n} counted as posted."
    if video.get("posted") and not video.get("extra"): video["slot_used"] = video["posted"]   # the slot stays used: no replacement video is sent
    video.pop("posted", None); video.update(status="skipped", confirmed=False)   # never comes back in the queue
    return f"↩️ Video {n} was not posted. It will not come back in the queue. No new video is sent."

def last_sent(state):
    sent = [v for v in state["videos"].values() if v.get("posted")]
    return max(sent, key=lambda v: v["posted"]) if sent else None

def morning(state):
    """The secretary: one message every morning at 07:30 Berlin time."""
    n = dt.datetime.now(TZ)
    for v in state["videos"].values():   # videos you did not post yesterday come back in the queue
        if v["status"] == "unposted" and v.get("unposted_day") != str(n.date()): v["status"] = "waiting"; v["decided"] = time.time()
    start = 7 * 60 + 30 if is_school_day(n.date()) else 9 * 60  # free days: later
    if n.hour * 60 + n.minute < start or state.get("secretary_day") == str(n.date()) or os.environ.get("JARVIS_ANYTIME"):
        return
    try:
        from team.agents import Secretary
        say(Secretary().run(state, {}).data["text"])
        state["secretary_day"] = str(n.date()); save(state)
    except Exception as e:
        print("secretary failed:", e, flush=True)

if __name__ == "__main__":
    run()
