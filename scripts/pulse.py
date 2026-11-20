#!/usr/bin/env python3
"""社区热度脉搏：给一个关键词，按时间段统计几个免登录社区的新帖量，并列出窗口内互动最高的条目。

用法：
  python3 pulse.py "<关键词>" [--en "<英文关键词>"] [--subreddits a,b] [--days 28] [--buckets 4]
                   [--sources hn,reddit,v2ex,bilibili,polymarket,hot] [--top 8]

- 位置参数用于 V2EX、B站和中文热榜；--en 用于 HN、Reddit、Polymarket（不给就用位置参数）。
- Reddit 走 arctic-shift 公开存档，必须用 --subreddits 指定版块，否则跳过。
- 输出 JSON 到标准输出。每个源的 weekly 按时间从旧到新排列；capped=true 表示平台计数有上限，只能看相对变化。
退出码：0=至少一个源成功；2=全部失败。只用 Python 标准库，不保存状态。
"""
import argparse
import calendar
import concurrent.futures
import html
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
TRANSIENT = (urllib.error.URLError, OSError, http.client.HTTPException)
HOT_BOARDS = {"weibo": "微博热搜", "zhihu": "知乎热榜", "bilibili-hot-search": "B站热搜",
              "douyin": "抖音热榜", "toutiao": "头条热榜", "baidu": "百度热搜"}


def get(url, headers=None, attempts=3, wait=3):
    """取文本；瞬时网络错误、429 和 5xx 重试，其余 HTTP 错误直接抛出。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    for i in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:  # 须先于 URLError 捕获
            if (e.code != 429 and e.code < 500) or i == attempts:
                raise
        except TRANSIENT:
            if i == attempts:
                raise
        time.sleep(wait * i)


def get_json(url, **kw):
    return json.loads(get(url, **kw))


def day(ts):
    return time.strftime("%Y-%m-%d", time.localtime(ts))


def clean(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def norm_url(url):
    if not url:
        return ""
    p = urllib.parse.urlsplit(url)
    key = (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()
    # 保留查询串：YouTube watch?v=、HN item?id= 都靠它区分；去掉 utm_ 跟踪参数
    query = "&".join(sorted(kv for kv in p.query.split("&") if kv and not kv.startswith("utm_")))
    return key + ("?" + query if query else "")


def mentions(query, text):
    """每个空格分隔的词都出现才算提到；用来筛掉模糊搜索带进来的无关结果。"""
    text = (text or "").lower()
    return all(tok in text for tok in query.lower().split())


def hn(q, buckets, top):
    base = "https://hn.algolia.com/api/v1/search?"
    count = lambda tag, a, b: get_json(base + urllib.parse.urlencode({
        "query": q, "tags": tag, "hitsPerPage": 0,
        "numericFilters": f"created_at_i>{a},created_at_i<={b}"}))["nbHits"]
    weekly = [count("story", a, b) for a, b in buckets]
    comments = [count("comment", a, b) for a, b in buckets]
    raw = get_json(base + urllib.parse.urlencode({
        "query": q, "tags": "story", "hitsPerPage": 50,
        "numericFilters": f"created_at_i>{buckets[0][0]}"}))["hits"]
    raw.sort(key=lambda h: -(h.get("points") or 0))
    items = [{
        "title": h.get("title", ""),
        "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}",
        "discussion": f"https://news.ycombinator.com/item?id={h['objectID']}",
        "date": h["created_at"][:10],
        "metrics": {"points": h.get("points"), "comments": h.get("num_comments")},
    } for h in raw[:top]]
    return {"weekly": weekly, "weekly_comments": comments, "top": items}


def arctic(path, **params):
    """arctic-shift 繁忙时返回 "Timeout. Maybe slow down a bit"（HTTP 200 或 422），等一会儿再试。"""
    url = f"https://arctic-shift.photon-reddit.com/api/{path}?" + urllib.parse.urlencode(params)
    for i in range(1, 6):
        try:
            data = get_json(url)
        except urllib.error.HTTPError as e:
            data = json.loads(e.read() or b"{}")
        if data.get("data") is not None:
            return data["data"]
        if "slow down" not in str(data.get("error")) or i == 5:
            raise RuntimeError(f"arctic-shift: {data.get('error')}")
        time.sleep(10 * i)


def reddit_sub(q, sub, buckets):
    after = day(buckets[0][0] - 86400)
    days = arctic("posts/search/aggregate", subreddit=sub, query=q,
                  aggregate="created_utc", frequency="day", after=after)
    weekly = [0] * len(buckets)
    for row in days:
        # 日桶的时间戳在 UTC 当天开始附近，取桶中点归入时间段，误差不超过一天
        ts = calendar.timegm(time.strptime(row["created_utc"][:19], "%Y-%m-%dT%H:%M:%S")) + 43200
        for k, (a, b) in enumerate(buckets):
            if a < ts <= b:
                weekly[k] += int(row["count"])
    # 接口不能按分数排序，只返回最新 100 条；帖子多时按时间段分别取，免得高分帖全来自最后一天
    spans = [(a, b) for (a, b), n in zip(buckets, weekly) if n] if sum(weekly) > 100 else [buckets[0][:1] + buckets[-1][1:]]
    posts = []
    for a, b in spans:
        time.sleep(5)
        posts += arctic("posts/search", subreddit=sub, query=q, after=a, before=b, limit=100,
                        fields="id,title,score,num_comments,created_utc,url,subreddit")
    return weekly, posts


def reddit(q, subs, buckets, top):
    if not subs:
        raise RuntimeError("没给 --subreddits，跳过（arctic-shift 按关键词搜索必须带版块）")
    weekly, posts, per_sub, errors = [0] * len(buckets), [], {}, {}
    for sub in subs:
        try:
            sub_weekly, sub_posts = reddit_sub(q, sub, buckets)
        except Exception as e:  # 单个版块失败不影响其他版块
            errors[sub] = f"{type(e).__name__}: {e}"[:200]
            continue
        per_sub[sub] = sub_weekly
        weekly = [x + y for x, y in zip(weekly, sub_weekly)]
        posts += sub_posts
        time.sleep(5)
    if not per_sub:
        raise RuntimeError(f"所有版块都失败：{errors}")
    posts.sort(key=lambda p: -(p.get("score") or 0))
    items = [{
        "title": p["title"],
        "url": p.get("url") or f"https://www.reddit.com/comments/{p['id']}",
        "discussion": f"https://www.reddit.com/r/{p['subreddit']}/comments/{p['id']}",
        "date": day(p["created_utc"]),
        "metrics": {"score": p.get("score"), "comments": p.get("num_comments"), "sub": p["subreddit"]},
    } for p in posts[:top]]
    return {"weekly": weekly, "per_subreddit": per_sub, "errors": errors, "top": items,
            "note": "分数是存档快照，可能比原帖低；帖子多的版块每段只取最新 100 条，段内较早的高分帖可能漏掉"}


def v2ex(q, buckets, top, live=25):
    base = "https://www.sov2ex.com/api/search?"
    # operator=and：每个词都要命中；默认 or 会把只提到其中一个词的帖子算进来
    weekly = [get_json(base + urllib.parse.urlencode({
        "q": q, "size": 0, "operator": "and", "gte": a, "lte": b}))["total"] for a, b in buckets]
    hits = get_json(base + urllib.parse.urlencode({
        "q": q, "size": live, "operator": "and", "sort": "sumup",
        "gte": buckets[0][0], "lte": buckets[-1][1]}))["hits"]
    # sov2ex 的回复数是收录时的快照（常常是 0），按相关度取前几条，再到 V2EX 官方接口取实时回复数。
    # 官方接口每个 IP 每小时 120 次，所以只查 live 条。
    topics = []
    for h in hits:
        try:
            t = get_json(f"https://www.v2ex.com/api/topics/show.json?id={h['_id']}")[0]
        except Exception:
            t = {"replies": h["_source"].get("replies"), "stale": True}
        topics.append((h, t))
        time.sleep(0.5)
    topics.sort(key=lambda x: -(x[1].get("replies") or 0))
    items = [{
        "title": h["_source"].get("title", ""),
        "url": f"https://www.v2ex.com/t/{h['_id']}",
        "date": h["_source"].get("created", "")[:10],
        "metrics": {"replies": t.get("replies"), "node": (t.get("node") or {}).get("title"),
                    **({"stale": True} if t.get("stale") else {})},
    } for h, t in topics[:top]]
    return {"weekly": weekly, "top": items,
            "note": f"只给按相关度前 {live} 条取了实时回复数；V2EX 接口没有点赞（感谢）数"}


def bilibili(q, buckets, top):
    buvid = get_json("https://api.bilibili.com/x/frontend/finger/spi")["data"]["b_3"]
    headers = {"Cookie": f"buvid3={buvid}", "Referer": "https://search.bilibili.com"}
    weekly, likes, videos = [], [], {}
    for a, b in buckets:
        data = get_json("https://api.bilibili.com/x/web-interface/search/type?" + urllib.parse.urlencode({
            "search_type": "video", "keyword": q, "order": "click",
            "pubtime_begin_s": a, "pubtime_end_s": b}), headers=headers)["data"]
        weekly.append(data.get("numResults") or 0)
        hits = [v for v in data.get("result") or []
                if mentions(q, clean(v.get("title")) + " " + (v.get("tag") or ""))]
        likes.append(sum(v.get("like") or 0 for v in hits))
        for v in hits:
            videos[v["bvid"]] = v
        time.sleep(1.5)  # 连续请求太快会触发 412 风控
    ranked = sorted(videos.values(), key=lambda v: -(v.get("like") or 0))
    items = [{
        "title": clean(v.get("title")),
        "url": f"https://www.bilibili.com/video/{v['bvid']}",
        "date": day(v["pubdate"]),
        "metrics": {"like": v.get("like"), "play": v.get("play"), "comments": v.get("review"),
                    "favorites": v.get("favorites"), "author": v.get("author")},
    } for v in ranked[:top]]
    return {"weekly": weekly, "capped": any(n >= 1000 for n in weekly),
            "weekly_top20_likes": likes, "top": items,
            "note": "搜索是模糊匹配，weekly 含无关视频且上限 1000；weekly_top20_likes 只算标题或标签含全部关键词的视频"}


def polymarket(q, top):
    data = get_json("https://gamma-api.polymarket.com/public-search?" + urllib.parse.urlencode({
        "q": q, "limit_per_type": 10, "events_status": "active"}))
    markets = []
    for e in data.get("events") or []:
        for m in (e.get("markets") or [])[:3]:
            prices = json.loads(m.get("outcomePrices") or "[]")
            markets.append({
                "title": m.get("question", ""),
                "url": f"https://polymarket.com/event/{e.get('slug')}",
                "metrics": {"yes": float(prices[0]) if prices else None,
                            "week_change": m.get("oneWeekPriceChange"),
                            "month_change": m.get("oneMonthPriceChange"),
                            "volume_1wk": round(float(m.get("volume1wk") or 0))},
            })
    markets.sort(key=lambda m: -m["metrics"]["volume_1wk"])
    return {"top": markets[:top], "note": "按标题模糊匹配，先核对盘口是不是在押这件事"}


def hot(q, top):
    """newsnow 聚合的中文热榜（第三方公共实例），看话题此刻在不在榜上。"""
    items, errors = [], {}
    for board, name in HOT_BOARDS.items():
        try:
            data = get_json(f"https://newsnow.busiyi.world/api/s?id={board}")
            items += [{"title": it["title"], "url": it.get("url"), "metrics": {"board": name, "rank": i + 1}}
                      for i, it in enumerate(data.get("items") or []) if mentions(q, it.get("title"))]
        except Exception as e:  # 单个榜失败不影响其他榜
            errors[name] = f"{type(e).__name__}: {e}"[:200]
    if len(errors) == len(HOT_BOARDS):
        raise RuntimeError(f"所有热榜都失败：{errors}")
    return {"top": items[:top], "boards_checked": len(HOT_BOARDS) - len(errors), "errors": errors}


def main():
    ap = argparse.ArgumentParser(description="社区热度脉搏：按时间段统计新帖量并列出高互动条目。")
    ap.add_argument("query", help="关键词，用于 V2EX、B站和中文热榜")
    ap.add_argument("--en", help="英文关键词，用于 HN、Reddit、Polymarket；不给就用 query")
    ap.add_argument("--subreddits", default="", help="逗号分隔的版块名，不带 r/")
    ap.add_argument("--days", type=int, default=28, help="时间窗天数，默认 28")
    ap.add_argument("--buckets", type=int, default=4, help="把时间窗切成几段，默认 4（每段 7 天）")
    ap.add_argument("--sources", default="hn,reddit,v2ex,bilibili,polymarket,hot", help="逗号分隔，默认全部")
    ap.add_argument("--top", type=int, default=8, help="每个源列出几条高互动条目")
    args = ap.parse_args()

    en = args.en or args.query
    now = int(time.time())
    step = args.days * 86400 // args.buckets
    edges = [now - k * step for k in range(args.buckets, -1, -1)]
    buckets = list(zip(edges[:-1], edges[1:]))
    subs = [s.strip().removeprefix("r/") for s in args.subreddits.split(",") if s.strip()]
    jobs = {
        "hn": lambda: hn(en, buckets, args.top),
        "reddit": lambda: reddit(en, subs, buckets, args.top),
        "v2ex": lambda: v2ex(args.query, buckets, args.top),
        "bilibili": lambda: bilibili(args.query, buckets, args.top),
        "polymarket": lambda: polymarket(en, args.top),
        "hot": lambda: hot(args.query, args.top),
    }
    wanted = [s.strip() for s in args.sources.split(",") if s.strip() in jobs]

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(wanted) or 1) as pool:
        futures = {name: pool.submit(jobs[name]) for name in wanted}
        for name, fut in futures.items():
            try:
                results[name] = {"ok": True, **fut.result()}
            except Exception as e:
                results[name] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}

    # 同一链接出现在几个社区：跨社区信号
    seen = {}
    for name, res in results.items():
        for it in res.get("top", []):
            key = norm_url(it.get("url"))
            if key:
                seen.setdefault(key, set()).add(name)
    for name, res in results.items():
        for it in res.get("top", []):
            others = seen.get(norm_url(it.get("url")), set()) - {name}
            if others:
                it["also_on"] = sorted(others)

    out = {
        "query": args.query, "en": en,
        "generated_at": time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
        "buckets": [f"{day(a)}~{day(b)}" for a, b in buckets],
        "sources": results,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(0 if any(r["ok"] for r in results.values()) else 2)


if __name__ == "__main__":
    main()
