"""Alle Video-Stile. Ein Stil ist ein Ordner cartoon/src/styles/<id>/ mit style.json und index.tsx, mehr ist zum Anmelden nicht nötig."""
import glob
import json
import os

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cartoon", "src", "styles")


def _load():
    found = []
    for p in glob.glob(os.path.join(DIR, "*", "style.json")):
        with open(p, encoding="utf-8") as f:
            found.append((os.path.basename(os.path.dirname(p)), json.load(f)))
    return dict(sorted(found, key=lambda x: (x[1].get("order", 99), x[0])))


STYLES = _load()


def or_default(v):
    """Unbekannte und alte Werte (lowpoly, diorama) springen auf den 2D-Comic um."""
    return v if v in STYLES else "cartoon"


def looks(preview_dir):
    """Liste für die Oberfläche. Ohne Vorschau-Clip bleibt das Standbild stehen.
    Stile ohne "tested": true in style.json tragen das Schild „Neu, noch nicht getestet“,
    bis ein Testvideo auf dem PC gut aussah."""
    return [{"id": k, "name": s["name"], "text": s["text"], "poster": f"/media/previews/{k}.jpg",
             "new": not s.get("tested", False),
             "clip": f"/media/previews/{k}.mp4" if os.path.exists(os.path.join(preview_dir, k + ".mp4")) else ""}
            for k, s in STYLES.items()]


CHOICE_SECONDS = 3.2


def add_choice(props, texts, last_part=True):
    """Stile mit "choice": true hängen an den letzten Part eine kurze Abstimmung an (A oder B, Antwort in die Kommentare)."""
    if not last_part or not STYLES.get(props["style"], {}).get("choice") or not props["scenes"]:
        return
    last, start = props["scenes"][-1], props["duration"]
    who = "me" if "me" in props["cast"] else next(iter(props["cast"]), "me")
    end = round(start + CHOICE_SECONDS, 3)
    props["scenes"].append({
        "start": start, "end": end, "bg": "purple", "burst": False, "setting": last["setting"], "setting_label": last.get("setting_label", ""),
        "actors": [{"id": who, "x": 0, "size": "close", "body": "Whatever", "face": "Cheeky", "face2": "Awe", "anim": "idle",
                    "anim2": "none", "talk": False, "flip": False, "enter": "none"}],
        "word": "", "item": "none", "bubble": "", "particles": "none", "beat": 0.35, "beat_sfx": "ding"})
    props.update(choice=texts, choiceStart=start, duration=end)
