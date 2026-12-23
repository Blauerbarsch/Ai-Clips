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
    """Liste für die Oberfläche. Ohne Vorschau-Clip bleibt das Standbild stehen."""
    return [{"id": k, "name": s["name"], "text": s["text"], "poster": f"/media/previews/{k}.jpg",
             "clip": f"/media/previews/{k}.mp4" if os.path.exists(os.path.join(preview_dir, k + ".mp4")) else ""}
            for k, s in STYLES.items()]
