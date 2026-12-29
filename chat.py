"""Free-text understanding for Jarvis, no AI key needed: turns normal sentences into the exact commands bot.py knows.
Returns a command string (e.g. 'skip 07', 'send 40', 'queue') or None."""
import re
SYN = {"christmas": "xmas", "xmas": "xmas", "weihnachten": "xmas", "note": "hold", "hold": "hold", "rap": "rhyme", "rhyme": "rhyme", "dance": "dance", "tanz": "dance",
       "myth": "myth", "tip": "tip", "breath": "breath", "pitch": "pitch", "shy": "shy", "colour": "colours", "colors": "colours", "kpop": "kpop", "hiphop": "hiphop"}
def _has(t, *words): return any(re.search(r"\b" + w, t) for w in words)
def find_video(t, videos):
    """number in the text, else a topic word that matches a waiting video's name."""
    m = re.search(r"\b(\d{1,2})\b", t)
    if m: return m.group(1).zfill(2)
    keys = {SYN[w] for w in re.findall(r"[a-zäöü]+", t) if w in SYN}
    for v in videos:
        n = v["name"].lower()
        if any(k in n for k in keys) and v["status"] in ("waiting", "approved"): return v["name"][:2]
    return None
def interpret(text, videos=()):
    t = text.lower().strip()
    if not t: return None
    if re.match(r"^((skip|send|next|done|posted|unposted)( \d{1,2})*|stats.*|morning|today|launch|queue|list|menu|gallery|videos|choose|agenda|plan|schedule|summary|sum|report|check|boss|health|help)$", t): return t  # exact commands still work
    if _has(t, "review all", "review the videos", "go through all", "go through the videos", "check all videos", "check all the videos", "review mode") or t.strip() == "review": return "review"
    if _has(t, "gallery", "menu", "let me choose", "choose a video", "choose another", "pick a video", "pick another", "show me the videos", "show me all"): return "menu"
    nums = re.findall(r"(followers|views|likes|saves|comments)\D{0,3}\d+|\d+\s*(followers|views|likes|saves|comments)", t)
    if nums: return "stats " + t
    m = re.match(r"^(i )?(did|finished|completed|done)( task| step| number)? (\d{1,2})", t)
    if m: return "done " + m.group(4)
    if _has(t, "launch", "start the app", "get the app started", "app checklist", "release the app", "publish the app"): return "launch"
    if _has(t, "help", "what can you", "commands", "hilfe"): return "help"
    if _has(t, "didn't post", "didnt post", "did not post", "not posted", "haven't posted", "havent posted", "never posted", "nicht gepostet", "nicht gepostet", "hab nicht gepostet"):
        n = find_video(t, videos); return "unposted " + n if n else "unposted"
    if _has(t, "i posted", "i did post", "i have posted", "already posted", "posted it", "posted this", "posted video", "hab gepostet", "habe gepostet", "ich habe") and not _has(t, "not", "n't"):
        n = find_video(t, videos); return "posted " + n if n else "posted"
    if _has(t, "send", "give me", "i want", "i need", "can i get", "can i have", "show me", "post", "schick", "gib mir", "gib") and not _has(t, "don't", "do not"):
        n = find_video(t, videos)
        if n: return ("send " if _has(t, "now", "right away", "immediately", "jetzt", "asap") else "next ") + n
        if _has(t, "video", "one", "next", "another", "more", "clip", "reel", "was neues", "naechste", "nächste"): return "send"   # "send me the next video" = the next planned video, right now
    if _has(t, "skip", "bad", "remove", "delete", "don't like", "do not like", "dont like", "bad video", "not good", "boring", "wrong", "weg", "ersetz", "replace", "another", "different one", "new one"):
        n = find_video(t, videos); return "skip " + n if n else "skip"
    if _has(t, "queue", "waiting", "how many", "what videos", "which videos", "what's coming", "whats coming", "what is coming", "list"): return "queue"
    if _has(t, "what do i have today", "what's today", "whats today", "what is today", "morning message", "videos for today", "post today", "heute"): return "morning"
    if _has(t, "when", "what time", "schedule", "today", "tomorrow", "next video", "agenda", "wann", "heute", "morgen"): return "agenda"
    if _has(t, "summary", "summar", "sum up", "news", "update", "this week", "how is it going", "how's it going", "status", "zusammenfassung"): return "summary"
    if _has(t, "check", "working", "broken", "problem", "error", "everything ok", "all good", "alive", "running", "fix", "läuft"): return "check"
    if _has(t, "no video", "didn't get", "did not get", "didnt get", "nothing came", "late", "where is", "missing"): return "check"
    return None
