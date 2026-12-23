"""Eigenes Programmfenster: Hauptfenster „AI Clips“ und Reddit-Fenster.

Linux: GTK 3 + WebKitGTK (System-Python mit python3-gi), Windows: pywebview mit Edge WebView2.
Klappt das Fenster nicht, öffnet start.sh / start.ps1 die Oberfläche im Browser.

Zwischen Oberfläche und Fenster gibt es zwei Funktionen in der Seite:
  window.aiclipsShell.openReddit(url)   Seite -> Fenster: Reddit-Fenster öffnen
  window.takePost(post)                 Fenster -> Seite: übernommener Beitrag
Die Reddit-Seite selbst bekommt keinen Zugriff auf das Programm.
"""
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REDDIT_HOME = "https://www.reddit.com/"
with open(os.path.join(os.path.dirname(__file__), "reddit_page.js"), encoding="utf-8") as _f:
    EXTRACT_JS = _f.read()


def data_dir():
    """Anmeldung bei Reddit bleibt hier gespeichert, nicht im Programmordner."""
    root = os.environ.get("LOCALAPPDATA") if os.name == "nt" else \
        os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    path = os.path.join(root or os.path.expanduser("~"), "ai-clips", "window")
    os.makedirs(path, mode=0o700, exist_ok=True)
    return path


def is_reddit(url):
    u = urlparse(url or "")
    host = (u.hostname or "").lower()
    return u.scheme == "https" and (host in ("reddit.com", "redd.it") or host.endswith((".reddit.com", ".redd.it")))


def is_post(url):
    return is_reddit(url) and "/comments/" in urlparse(url).path


def finish_post(raw, server):
    """Ergebnis von reddit_page.js prüfen. Kennt das Skript den Seitenaufbau nicht, hilft die Texterkennung."""
    post = json.loads(raw) if raw else {}
    if post.get("error"):
        raise ValueError(post["error"])
    text = post.pop("text", "")
    if not post.get("title") and text:
        req = urllib.request.Request(server + "/api/reddit/parse", json.dumps({"text": text, "url": post["url"]}).encode(),
                                     {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                post = json.load(r)
        except urllib.error.HTTPError:
            post = {}
    if not post.get("title"):
        raise ValueError("Beitrag nicht erkannt. Bitte Text markieren, kopieren und in AI Clips einfügen.")
    if not post.get("body"):
        raise ValueError("Dieser Beitrag hat keinen Text, nur ein Bild, Video oder einen Link.")
    return post


def take_js(post):
    # JSON ist gültiges JavaScript; der Beitrag wird als Daten übergeben, nie als Code zusammengesetzt
    return "window.takePost(" + json.dumps(post) + ")"
