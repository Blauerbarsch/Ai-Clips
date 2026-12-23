"""Reddit-Seite der Oberfläche: eingefügte Beiträge erkennen und lokal merken.

Es wird bewusst nichts automatisch von Reddit geladen. Reddit sperrt den Abruf ohne Zugang
(.json seit Mai 2026, RSS seit 13.11.2026) und nimmt seit 31.10.2026 keine neuen API-Anträge an.
Beiträge öffnet man deshalb im eigenen Browser und fügt den Text hier ein.
"""
import json
import os
import re
import threading
import time
import uuid
from urllib.parse import unquote, urlparse

LOCK = threading.Lock()
MAX_CHARS = 200_000
SUB_RE = re.compile(r"^[A-Za-z0-9_]{2,24}$")

# Zeilen, die beim Kopieren einer Reddit-Seite mitkommen, aber nicht zum Beitrag gehören
_AGO = (r"(?:(?:vor\s+)?\d+\s*(?:Sek|Min|Std|Tag|Wo|Mon|Jahr)\w*\.?(?:\s+her)?"
        r"|\d+\s*(?:s|m|h|d|w|mo|y|sec|min|hr|second|minute|hour|day|week|month|year)s?\.?(?:\s+ago)?)")
_JUNK = re.compile(
    r"^(?:[•·|]+|" + _AGO + r"|upvotes?|downvotes?|vote|share|save|hide|report|award|reply|follow|join|give award"
    r"|teilen|speichern|melden|antworten|beitreten|folgen|hochwählen|runterwählen|positiv bewerten|negativ bewerten"
    r"|go to \w+|zu \w+ (?:gehen|wechseln)|open (?:post )?(?:menu|options)|nsfw|spoiler|op|archived post.*"
    r"|(?:avatar|icon) .*|(?:u|r)/\S+ (?:avatar|icon)|\d+ (?:comments?|kommentare?)(?: .*)?"
    r"|comments?|kommentare?|[\d.,]+\s*[kKmM]?|sort by:?.*|sortieren nach:?.*)$", re.I)
# Ab hier beginnen Knopfleiste oder Kommentare
_END = re.compile(r"^(?:add a comment|join the conversation|kommentar hinzufügen|an der unterhaltung teilnehmen"
                  r"|all \d+ comments|alle \d+ kommentare|sort by:?.*|sortieren nach:?.*"
                  r"|\d+ comments? share.*)$", re.I)
_USER = re.compile(r"^(?:(?:posted by|submitted by|von)\s+)?/?u/([A-Za-z0-9_-]{3,20})(?:\s*[•·].*)?$", re.I)
_SUB = re.compile(r"^/?r/([A-Za-z0-9_]{2,24})(?:\s*[•·].*)?$", re.I)
_OLD = re.compile(r"^submitted\s+.*?\bby\s+/?(?:u/)?([A-Za-z0-9_-]{3,20})\b.*$", re.I)


def parse_url(url):
    """Link prüfen: nur reddit.com. Liefert bereinigte Adresse, Subreddit und Beitrags-ID."""
    url = (url or "").strip()
    if not url:
        return {"url": "", "subreddit": "", "id": ""}
    if "://" not in url:
        url = "https://" + url
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https") or not (host in ("reddit.com", "redd.it") or host.endswith(".reddit.com")):
        raise ValueError("Das ist kein Reddit-Link.")
    path = unquote(u.path).rstrip("/")
    if host == "redd.it":
        pid = path.strip("/")
        if not re.fullmatch(r"[a-z0-9]+", pid):
            raise ValueError("Der Reddit-Link ist unvollständig.")
        return {"url": f"https://redd.it/{pid}", "subreddit": "", "id": pid}
    m = re.match(r"^/r/([A-Za-z0-9_]{2,24})(?:/comments/([a-z0-9]+)|/s/([A-Za-z0-9]+))?", path)
    if m and m.group(2):
        return {"url": f"https://www.reddit.com/r/{m.group(1)}/comments/{m.group(2)}/",
                "subreddit": m.group(1), "id": m.group(2)}
    if m and m.group(3):
        return {"url": f"https://www.reddit.com/r/{m.group(1)}/s/{m.group(3)}", "subreddit": m.group(1), "id": ""}
    m = re.match(r"^/comments/([a-z0-9]+)", path)
    if m:
        return {"url": f"https://www.reddit.com/comments/{m.group(1)}/", "subreddit": "", "id": m.group(1)}
    raise ValueError("Bitte den Link zu einem einzelnen Beitrag nehmen.")


def parse_paste(text):
    """Kopierten Beitrag in Titel, Text, Autor und Subreddit zerlegen (alles bleibt danach änderbar).

    Oberhalb des Titels wird aufgeräumt, im Text selbst nur am Ende. So geht kein Satz verloren.
    """
    text = (text or "").replace("\r", "").replace("\u00a0", " ").replace("\u200b", "")
    if len(text) > MAX_CHARS:
        raise ValueError("Der Text ist zu lang. Bitte nur einen Beitrag einfügen.")
    lines = [l.strip() for l in text.split("\n")]
    author = sub = title = ""
    i, seen_ago = 0, False
    while i < len(lines):
        l = lines[i]
        i += 1
        if not l:
            continue
        m = _SUB.match(l)
        if m:
            sub = sub or m.group(1)
            seen_ago = bool(re.search(r"[•·]", l))
            continue
        m = _USER.match(l) or _OLD.match(l)
        if m:
            author = author or m.group(1)
            seen_ago = False
            continue
        if _JUNK.match(l):
            seen_ago = seen_ago or bool(sub and re.fullmatch(_AGO, l, re.I))
            continue
        # Neue Reddit-Ansicht: nach r/name und Zeitangabe steht der Name ohne "u/"
        if seen_ago and not author and re.fullmatch(r"[A-Za-z0-9_-]{3,20}", l):
            author, seen_ago = l, False
            continue
        title = re.sub(r"\s*\(self\.\w+\)$", "", l)
        break
    body = lines[i:]
    # Alte Reddit-Ansicht: Autorzeile steht direkt unter dem Titel
    head = [k for k, l in enumerate(body) if l][:2]
    for k in head:
        m = _OLD.match(body[k]) or _USER.match(body[k])
        if m:
            author = author or m.group(1)
            body = body[k + 1:]
            break
    for k, l in enumerate(body):
        if _END.match(l):
            body = body[:k]
            break
    while body and (not body[-1] or _JUNK.match(body[-1])):
        body.pop()
    while body and not body[0]:
        body.pop(0)
    return {"title": title, "body": re.sub(r"\n{3,}", "\n\n", "\n".join(body)).strip(),
            "author": author, "subreddit": sub}


def clean_name(value, prefix):
    return re.sub(rf"^/?{prefix}/", "", (value or "").strip(), flags=re.I).strip("/ ")


class Store:
    """Gemerkte Beiträge und eigene Subreddits, nur lokal auf diesem Rechner."""

    def __init__(self, path):
        self.path = path

    def _read(self):
        if not os.path.exists(self.path):
            return {"posts": [], "subs": []}
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(self.path + ".tmp", self.path)

    def all(self):
        with LOCK:
            return self._read()

    def save(self, d):
        link = parse_url(d.get("url"))
        title, body = (d.get("title") or "").strip(), (d.get("body") or "").strip()
        if not title or not body:
            raise ValueError("Titel und Text dürfen nicht leer sein.")
        if len(body) > MAX_CHARS:
            raise ValueError("Der Text ist zu lang.")
        author, sub = clean_name(d.get("author"), "u"), clean_name(d.get("subreddit"), "r") or link["subreddit"]
        if author and not re.fullmatch(r"[A-Za-z0-9_-]{3,20}", author):
            raise ValueError("Der Autorenname sieht nicht wie ein Reddit-Name aus.")
        if sub and not SUB_RE.match(sub):
            raise ValueError("Der Subreddit-Name ist ungültig.")
        with LOCK:
            data = self._read()
            pid = d.get("id")
            # Denselben Beitrag nicht doppelt speichern
            old = next((p for p in data["posts"] if p["id"] == pid or (link["url"] and p["url"] == link["url"])), None)
            post = {"id": old["id"] if old else uuid.uuid4().hex[:10], "title": title, "body": body, "author": author,
                    "subreddit": sub, "url": link["url"], "reddit_id": link["id"],
                    "saved": old["saved"] if old else time.time()}
            data["posts"] = [post] + [p for p in data["posts"] if p is not old]
            self._write(data)
        return post

    def delete(self, pid):
        with LOCK:
            data = self._read()
            data["posts"] = [p for p in data["posts"] if p["id"] != pid]
            self._write(data)

    def set_sub(self, name, remove=False):
        name = clean_name(name, "r")
        if not SUB_RE.match(name):
            raise ValueError("Bitte nur den Namen eingeben, zum Beispiel tifu.")
        with LOCK:
            data = self._read()
            data["subs"] = [s for s in data["subs"] if s.lower() != name.lower()] + ([] if remove else [name])
            self._write(data)
        return data["subs"]
