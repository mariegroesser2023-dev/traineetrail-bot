"""Viral scout: finds short videos that are going viral RIGHT NOW in and around our niche, with the official YouTube Data API (free key, secret YT_API_KEY).
It looks for outliers: many more views than the channel has subscribers. Then it is the format that worked, not the fame. We take the mechanic, never the video, text, sound or look."""
import os, sys, json, re, datetime as dt, urllib.parse, urllib.request, pathlib
API = "https://www.googleapis.com/youtube/v3/"
QUERIES = ["singing challenge", "can you sing this note", "rap challenge finish the line", "dance challenge follow along", "rhythm challenge",
           "guess the song challenge", "vocal coach reacts", "kpop trainee", "singer pov funny", "dancer pov funny",
           "can you do this challenge", "animated story funny"]   # the last two: other niches, to borrow ideas from
OUT = pathlib.Path(os.environ.get("VIRAL_OUT", "viral_out"))

def get(path, **p):
    p["key"] = os.environ["YT_API_KEY"]
    try:
        with urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"YouTube said {e.code}: " + re.sub(r"key=[^&\"\s]+", "key=***", e.read().decode("utf8", "replace"))[:300]) from None

def seconds(iso):
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "") 
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0

def scout(days=30, top=20):
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {}
    for q in QUERIES:
        for it in get("search", part="snippet", q=q, type="video", videoDuration="short", order="viewCount", publishedAfter=since, maxResults=25, relevanceLanguage="en", safeSearch="strict").get("items", []):
            found.setdefault(it["id"]["videoId"], q)
    ids, rows = list(found), []
    for k in range(0, len(ids), 50):
        rows += get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k + 50])).get("items", [])
    ch, cids = {}, list({r["snippet"]["channelId"] for r in rows})
    for k in range(0, len(cids), 50):
        for c in get("channels", part="statistics", id=",".join(cids[k:k + 50])).get("items", []): ch[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
    res = []
    for r in rows:
        s, st = r["snippet"], r["statistics"]; views = int(st.get("viewCount", 0)); sec = seconds(r["contentDetails"].get("duration")); subs = ch.get(s["channelId"], 0)
        if sec > 75 or views < 20000: continue
        age = max(1, (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))).days)
        res.append(dict(id=r["id"], title=s["title"], channel=s["channelTitle"], views=views, subs=subs, ratio=round(views / max(subs, 1000), 1), per_day=views // age, comments=int(st.get("commentCount", 0)), likes=int(st.get("likeCount", 0)),
                        sec=sec, query=found[r["id"]], lang=s.get("defaultAudioLanguage", ""), desc=s.get("description", "")[:200]))
    res.sort(key=lambda x: -x["ratio"] * min(x["per_day"], 200000) ** .5)
    seen, out = {}, []
    for x in res:   # max 2 per channel, so one big channel does not fill the list
        if seen.get(x["channel"], 0) < 2: out.append(x); seen[x["channel"]] = seen.get(x["channel"], 0) + 1
    return out[:top]

def main():
    if not os.environ.get("YT_API_KEY"): print("No YT_API_KEY yet: nothing to do."); return
    OUT.mkdir(exist_ok=True); res = scout(int(os.environ.get("DAYS") or 30))
    json.dump(res, open(OUT / "viral.json", "w"), indent=1, ensure_ascii=False)
    for x in res:
        print(f"{x['views']:>10,} views | {x['subs']:>9,} subs | x{x['ratio']} | {x['sec']}s | {x['comments']} comments | {x['title']} | {x['channel']} | https://youtube.com/shorts/{x['id']}")
        try: urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{x['id']}/hqdefault.jpg", OUT / f"{x['id']}.jpg")
        except Exception as e: print("no picture", x["id"], e)
if __name__ == "__main__": main()
