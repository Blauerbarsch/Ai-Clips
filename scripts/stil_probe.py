#!/usr/bin/env python3
"""Zeigt einen Stil als Standbilder, ohne Stimme und ohne Video.

python scripts/stil_probe.py <stil> --story hfy-01-de --out ORDNER     ein Bild pro Szene einer Story aus der Sammlung
python scripts/stil_probe.py <stil> --bogen --out ORDNER               alle Gesichter, Haltungen, Bewegungen, Orte, Gegenstände
Dazu entsteht ORDNER/bogen.jpg mit allen Bildern."""
import argparse
import glob
import json
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from PIL import Image  # noqa: E402

from rvf import cartoon_plan as cp, lang as langs, styles, textproc  # noqa: E402

LOOKS = [{"hair": "Long", "color": "#ffd54f"}, {"hair": "Beanie", "color": "#69f0ae", "accessory": "GlassRoundThick"},
         {"hair": "GrayBun", "color": "#f48fb1"}, {"hair": "Pomp", "color": "#90caf9", "facialHair": "Handlebars"}]
# a4 bis a10: je eine Art, für die Weltraum-Bilder am Ende des Bogens
LOOKS += [{"hair": "ShortCurly", "color": c, "species": sp} for sp, c in zip(cp.SPECIES[1:], cp.COLORS)]


def sheet_scenes():
    base = {**cp.DEFAULTS, "bg": "blue", "setting": "none"}

    def actor(**k):
        return {"id": "a0", "x": 0, "size": "close", "body": "Shirt", "face": "Calm", "face2": "none", "anim": "idle",
                "anim2": "none", "talk": False, "flip": False, "enter": "none", **k}
    out = [dict(base, actors=[actor(face=f, id=f"a{i % 4}")], word=f[:9].upper()) for i, f in enumerate(cp.FACES)]
    out += [dict(base, actors=[actor(body=b, size="full", id=f"a{i % 4}")], word=b[:9].upper()) for i, b in enumerate(cp.BODY_FULL)]
    out += [dict(base, actors=[actor(body=b, id=f"a{i % 4}")], word=b[:9].upper()) for i, b in enumerate(cp.BODY_CLOSE)]
    out += [dict(base, actors=[actor(anim=a, size="full", body="ShirtPantsWB", face="Hectic")], word=a.upper()) for a in cp.ANIMS]
    out += [dict(base, bg=cp.BGS[i % len(cp.BGS)], setting=s, setting_label="HR", bubble="Was machst du hier?", bubble_actor="a1",
                 actors=[actor(id="a0", x=-0.8, size="full", body="Doc"), actor(id="a1", x=0.8, size="full", body="EasingWB", flip=True, talk=True)])
            for i, s in enumerate(cp.SETTINGS) if s not in cp.SPACE]
    out += [dict(base, item=s, item_label="TEST" if i % 3 == 0 else "", bg=cp.BGS[i % len(cp.BGS)], particles=cp.PARTICLES[i % len(cp.PARTICLES)],
                 particles_actor="a2", actors=[actor(id="a2", x=-0.7, size="full", body="ShirtPantsWB", face="Awe")])
            for i, s in enumerate(cp.ITEMS[1:])]
    kinds = range(4, len(LOOKS))
    out += [dict(base, word=LOOKS[k]["species"][-9:].upper(), actors=[actor(id=f"a{k}", face=cp.FACES[k * 2], talk=True)]) for k in kinds]
    out += [dict(base, setting=s, setting_label="DECK 9", bg=cp.BGS[8 if i % 2 else i], item=cp.ITEMS[-7 + i] if i % 2 else "none",
                 actors=[actor(id=f"a{4 + i}", x=-0.8, size="full", body="PointingFingerWB", face="SmileBig")]
                 + ([] if i % 2 else [actor(id=f"a{4 + (i + 3) % 6}", x=0.8, size="full", body="CrossedArmsWB", face="Angry", flip=True)]))
            for i, s in enumerate(cp.SPACE)]
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("style", choices=list(styles.STYLES))
    a.add_argument("--story", default="drama-01-de")
    a.add_argument("--bogen", action="store_true")
    a.add_argument("--sprache", default="", help="z. B. ja: Texte der Einblendungen in dieser Sprache")
    a.add_argument("--part", default="", help="Part-Schild, z. B. \"TEIL 1/3\"")
    a.add_argument("--zeit", default="", help="Sekunden statt Szenen, z. B. 0.5,1.2 (eine Szene dauert 3 s)")
    a.add_argument("--nur", default="", help="nur diese Szenen, z. B. 0,3,7")
    a.add_argument("--breite", type=int, default=1080)
    a.add_argument("--hoehe", type=int, default=1920)
    a.add_argument("--massstab", type=float, default=0.25)
    a.add_argument("--spalten", type=int, default=8)
    a.add_argument("--out", required=True)
    a = a.parse_args()
    dur, title, words = 3.0, "", []
    if a.bogen:
        scs, cast, sub, hot = sheet_scenes(), {f"a{i}": v for i, v in enumerate(LOOKS)}, "probe", []
    else:
        lib = {s["id"]: s for s in json.load(open(os.path.join(BASE, "library", "stories.json"), encoding="utf-8"))}
        if a.story not in lib:
            sys.exit("Unbekannte Story. Es gibt: " + ", ".join(lib))
        st = lib[a.story]
        scs, cast, sub, hot, title = st["plan"]["scenes"], st["plan"]["cast"], st["subreddit"], st["plan"]["hot_words"], st["title"]
        texts = [title] + textproc.sentences(st["body"])
        for i, sc in enumerate(scs):
            ws = " ".join(texts[sc["first_sentence"]:sc["last_sentence"] + 1]).split()
            words += [{"s": i * dur + k * 2.9 / len(ws), "e": i * dur + (k + 1) * 2.9 / len(ws), "w": w} for k, w in enumerate(ws)]
    props = {"style": a.style, "width": a.breite, "height": a.hoehe, "duration": len(scs) * dur + 0.6, "voice": "voice.wav",
             "subreddit": sub, "title": title, "titleEnd": 0.01 if a.bogen else 2.5, "cast": cast, "words": words, "captions": not a.bogen,
             "hot": hot, "scenes": [{**s, "start": i * dur, "end": (i + 1) * dur} for i, s in enumerate(scs)]}
    os.makedirs(a.out, exist_ok=True)
    for old in glob.glob(os.path.join(a.out, "[0-9][0-9].jpg")):
        os.remove(old)
    lang = a.sprache or ("en" if a.story.endswith("-en") else "de")
    props.update(lang=lang, partLabel=a.part)
    styles.add_choice(props, langs.choice(lang))
    pp = os.path.join(a.out, "props.json")
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(props, f)
    pick = [int(x) for x in a.nur.split(",")] if a.nur else range(len(scs))
    times = ",".join(f"{i * dur + 2.57:.2f}" for i in pick)
    times = a.zeit or times
    subprocess.run(["node", "stills.mjs", os.path.abspath(pp), os.path.abspath(a.out), times, str(a.massstab)],
                   cwd=os.path.join(BASE, "cartoon"), check=True)
    ims = [Image.open(p) for p in sorted(glob.glob(os.path.join(a.out, "[0-9][0-9].jpg")))]
    w, h = ims[0].size
    n = min(a.spalten, len(ims))
    sheet = Image.new("RGB", (w * n, h * ((len(ims) + n - 1) // n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (i % n * w, i // n * h))
    sheet.save(os.path.join(a.out, "bogen.jpg"), quality=88)
    print(f"{len(ims)} Bilder: {os.path.join(a.out, 'bogen.jpg')}")


if __name__ == "__main__":
    main()
