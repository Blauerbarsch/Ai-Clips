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
_AGO = (r"(?:vor\s+(?:\d+|einem|einer|ein)\s*\w+\.?|\d+\s*(?:Sek|Min|Std|Tag|Wo|Mon|Jahr)\w*\.?(?:\s+her)?|just now|gerade eben|yesterday|gestern"
        r"|\d+\s*(?:s|m|h|d|w|mo|y|sec|min|hr|second|minute|hour|day|week|month|year)s?\.?(?:\s+ago)?)")
_NUM = r"[\d.,]+\s*(?:[kKmM]|Tsd\.?|Mio\.?)?"
_ACTION = (r"upvotes?|downvotes?|votes?|share|save|hide|report|reply|give award|go to comments|\d+ awards?|awards?"
           r"|teilen|speichern|melden|antworten|hochwählen|runterwählen|positiv bewerten|negativ bewerten|positive stimme"
           r"|negative stimme|auszeichnung(?:en)?|zu (?:den )?kommentaren(?: \w+)?"
           r"|" + _NUM + r" (?:comments?|kommentare?|upvotes?)(?: .*)?|comments?|kommentare?")
_JUNK = re.compile(
    r"^(?:[•·|]+|" + _AGO + r"|" + _NUM + r"|" + _ACTION + r"|follow|join|joined|beitreten|beigetreten|folgen"
    r"|back|zurück|skip to (?:main )?content|zum hauptinhalt (?:springen|wechseln)|open (?:post )?(?:menu|options).*"
    r"|go to \w+|zu (?:r/)?\w+ (?:gehen|wechseln)|weiter zu \w+|nsfw|spoiler|op|edited.*ago|bearbeitet.*|archived post.*"
    r"|(?:avatar|icon) .*|\S+(?:'s)? (?:avatar|icon)|read more|mehr lesen|sort(?:ed)? by:?.*|sortieren nach:?.*)$", re.I)
_ACTION_RE = re.compile(r"^(?:" + _ACTION + r")$", re.I)
# Ab hier beginnen Knopfleiste oder Kommentare
_END = re.compile(r"^(?:add a comment|join the conversation|kommentar hinzufügen|an der unterhaltung teilnehmen"
                  r"|(?:all|alle|top) \d+ (?:comments|kommentare)|sort(?:ed)? by:.*|sortieren nach:.*"
                  r"|comments section|kommentarbereich|search comments|kommentare (?:durch)?suchen"
                  r"|\d+ (?:comments?|kommentare?) (?:share|teilen).*)$", re.I)
_TAIL = r"(?:\s*[•·].*|\s+" + _AGO + r")?$"
_USER = re.compile(r"^(?:(?:posted by|submitted by|gepostet von|von)\s+)?/?u/([A-Za-z0-9_-]{3,20})" + _TAIL, re.I)
_SUB = re.compile(r"^/?r/([A-Za-z0-9_]{2,24})" + _TAIL, re.I)
_OLD = re.compile(r"^(?:submitted|eingereicht)\s+.*?\b(?:by|von)\s+/?(?:u/)?([A-Za-z0-9_-]{3,20})\b.*$", re.I)
_NAME = re.compile(r"^[A-Za-z0-9_-]{3,20}$")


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


def _is_ago(line):
    return re.fullmatch(_AGO, line, re.I) is not None


def _find_header(lines):
    """Kopfzeile des Beitrags suchen: r/name, Zeitangabe, Autor. Liefert (Autor, Subreddit, Zeile danach) oder None."""
    top = [k for k, l in enumerate(lines) if l][:16]
    for pos, k in enumerate(top):
        if _SUB.match(lines[k]) or _USER.match(lines[k]):
            break
        # Davor darf nur Navigation stehen, sonst ist es schon der Beitrag
        if not (_JUNK.match(lines[k]) or (len(lines[k].split()) <= 3 and not re.search(r"[.!?:,]", lines[k]))):
            return None
    else:
        return None
    known_nav = all(_JUNK.match(lines[k]) for k in top[:pos])
    author = sub = ""
    ago = False
    end = top[pos]
    for k in top[pos:]:
        l = lines[k]
        ms, mu = _SUB.match(l), _USER.match(l)
        if ms and not sub:
            sub = ms.group(1)
            ago = ago or bool(re.search(r"[•·]|\s", l))
        elif mu and not author:
            author = mu.group(1)
            ago = ago or bool(re.search(r"[•·]|\s", l))
        elif _JUNK.match(l):
            ago = ago or _is_ago(l)
        elif ago and sub and not author and _NAME.match(l):
            author = l  # Ansicht ohne "u/" vor dem Namen
        else:
            break
        end = k + 1
    # Unbekannte Wörter vor dem Kopf nur überspringen, wenn der Kopf eindeutig ist
    return (author, sub, end) if known_nav or (sub and ago) else None


def _cut_end(body):
    """Knopfleiste und Kommentare am Ende abschneiden."""
    idx = [k for k, l in enumerate(body) if l]
    for n, k in enumerate(idx):
        if _END.match(body[k]):
            return body[:k]
        run = [body[x] for x in idx[n:n + 3]]
        if len(run) == 3 and all(_JUNK.match(l) for l in run) and any(_ACTION_RE.match(l) for l in run):
            return body[:k]
    while body and (not body[-1] or _JUNK.match(body[-1])):
        body = body[:-1]
    return body


def parse_paste(text):
    """Kopierten Beitrag in Titel, Text, Autor und Subreddit zerlegen (alles bleibt danach änderbar)."""
    text = (text or "").replace("\r", "").replace("\u00a0", " ")
    text = re.sub("[\u200b\u200e\u200f\ufeff]", "", text)
    if len(text) > MAX_CHARS:
        raise ValueError("Der Text ist zu lang. Bitte nur einen Beitrag einfügen.")
    lines = [l.strip() for l in text.split("\n")]
    author = sub = title = ""
    top = [k for k, l in enumerate(lines) if l][:16]
    old = next((n for n, k in enumerate(top) if _OLD.match(lines[k])), None)
    if old:  # altes Reddit: der Titel steht über der Autorzeile
        author = _OLD.match(lines[top[old]]).group(1)
        before = [lines[k] for k in top[:old] if not _JUNK.match(lines[k])]
        m = re.search(r"\(self\.(\w+)\)\s*$", before[-1]) if before else None
        if m:
            sub = m.group(1)
            before[-1] = before[-1][:m.start()].strip()
        before = [l for l in before if l]
        title = before[-1] if before else ""
        body = lines[top[old] + 1:]
    else:
        head = _find_header(lines)
        i = 0
        if head:
            author, sub, i = head
        while i < len(lines) and (not lines[i] or _JUNK.match(lines[i])):
            i += 1
        title = lines[i] if i < len(lines) else ""
        body = lines[i + 1:]
        # Flair (z. B. „S“): steht ohne Leerzeile direkt unter dem Titel, danach folgt eine Leerzeile
        if head and len(body) > 2 and body[0] and not body[1] and len(body[0]) <= 30 \
                and len(body[0].split()) <= 4 and not re.search(r"[.!?:,…\"”]$", body[0]):
            body = body[1:]
        elif head and body and re.fullmatch(r"S|M|L|XL|NSFW|Spoiler", body[0]):
            body = body[1:]
    body = _cut_end(body)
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
