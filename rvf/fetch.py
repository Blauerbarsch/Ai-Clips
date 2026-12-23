"""Holt Storys von Reddit.

Geht nur mit einem schon vorhandenen, von Reddit freigegebenen Zugang
(REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET). Neue Zugänge vergibt Reddit seit dem
31.10.2026 nicht mehr, die restlichen enden im März 2027. Ohne Zugang: Beiträge
in der Oberfläche unter „Reddit“ einfügen.
"""
import base64
import json
import os
import time
import urllib.parse
import urllib.request

_token = {"value": None, "exp": 0}


def _get_token(ua):
    cid, secret = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_CLIENT_SECRET")
    if not (cid and secret):
        return None
    if _token["value"] and time.time() < _token["exp"] - 60:
        return _token["value"]
    req = urllib.request.Request(
        "https://www.reddit.com/api/v1/access_token",
        data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
        headers={"User-Agent": ua,
                 "Authorization": "Basic " + base64.b64encode(f"{cid}:{secret}".encode()).decode()})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    _token.update(value=data["access_token"], exp=time.time() + data.get("expires_in", 3600))
    return _token["value"]


def _get_json(path, params, ua):
    token = _get_token(ua)
    if not token:
        raise RuntimeError("Reddit erlaubt den Abruf nur mit freigegebenem Zugang. "
                           "Beiträge bitte in der Oberfläche unter „Reddit“ einfügen.")
    url = f"https://oauth.reddit.com{path}?{urllib.parse.urlencode(params)}"
    headers = {"User-Agent": ua, "Authorization": f"Bearer {token}"}
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(10 * (attempt + 1))
                continue
            raise


def fetch_subreddit(sub, sort="top", time_filter="week", limit=100, ua="story-video-factory/1.0"):
    params = {"limit": limit, "raw_json": 1}
    if sort == "top":
        params["t"] = time_filter
    data = _get_json(f"/r/{sub}/{sort}", params, ua)
    posts = []
    for child in data.get("data", {}).get("children", []):
        p = child.get("data", {})
        posts.append({
            "id": p.get("id"),
            "subreddit": p.get("subreddit"),
            "author": p.get("author"),
            "title": p.get("title", ""),
            "body": p.get("selftext", ""),
            "score": p.get("score", 0),
            "url": "https://www.reddit.com" + p.get("permalink", ""),
            "over_18": p.get("over_18", False),
            "stickied": p.get("stickied", False),
            "is_self": p.get("is_self", False),
            "flair": p.get("link_flair_text") or "",
        })
    return posts


def acceptable(post, prof):
    if not post["is_self"] or post["stickied"] or post["over_18"]:
        return False
    if post["author"] in (None, "[deleted]", "AutoModerator"):
        return False
    if post["body"].strip() in ("", "[removed]", "[deleted]"):
        return False
    if post["score"] < prof.get("min_score", 0):
        return False
    if post["flair"] and post["flair"] in prof.get("skip_flairs", []):
        return False
    n = len(post["body"].split())
    return prof.get("min_words", 0) <= n <= prof.get("max_words", 10**9)
