"""Zeichnet Dinge, für die es keinen fertigen Baustein gibt (Fahrrad aus Schlamm, Rakete, Triebwerk im Schnitt …).

Der Szenenplan beschreibt so ein Ding in wenigen englischen Wörtern (scene["show"]). Das Bild-Modell in ComfyUI zeichnet es im
Look des gewählten Stils vor weißem Grund, cutout() stellt es frei, und cartoon/src/shown.tsx bewegt es im Video.
Alles läuft lokal. Jedes Bild wird nur einmal gezeichnet und danach aus cache/things genommen.
Ohne ComfyUI oder Bild-Modell entsteht das Video trotzdem, dann stehen dort wie früher die Figuren."""
import hashlib
import http.client
import os
import re
import time

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat

from . import comfy, styles, visuals

LIMIT = 40          # höchstens so viele neue Bilder pro Story …
BUDGET = 180        # … und höchstens so viele Sekunden Zeichnen (ohne Laden des Modells). Schnelle Rechner schaffen alles.
AT_LEAST = 8        # so viele entstehen auch auf langsamen Rechnern
FILLER = {"a", "an", "the", "of", "made", "from", "out", "pair", "piece", "set", "single", "simple", "plain", "one", "some"}
STATE = {"broken", "cracked", "burning", "empty", "full", "open", "closed", "cut", "half", "finished", "unfinished", "exploded",
         "exploding", "melted", "melting", "destroyed", "scratched", "scratches", "crack", "cracks", "snapped", "wet", "bent", "torn", "dirty", "clean", "part", "parts", "inside", "no", "without"}
SIZE = 768
MODEL = "flux1-schnell-fp8.safetensors"
NO_MODEL = "Das Bild-Modell fehlt. Du kannst es auf der Seite „Einrichtung“ dazunehmen."
GREEN = r"\b(green|plant|tree|leaf|leaves|grass|cactus|frog|crocodile|cucumber|broccoli|slime)"
LOOK = "comic sticker illustration, thick black ink outlines, flat bold cel-shaded colors"
FRAME = "single object, whole object visible, centered with empty space around it, plain solid {} background, no text, no people"


def prompt(what, style):
    look = styles.STYLES.get(style, {})
    # Mit Aufkleber-Rand darf es in den Lücken (Speichen, Rahmen) weiß bleiben, sonst muss man hindurchsehen können: grüner Grund
    back = "white" if look.get("thing_border", True) else "blue" if re.search(GREEN, what, re.I) else "bright green"
    return f"{what}, {look.get('thing', LOOK)}, {FRAME.format(back)}"


def _key(text):
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def cutout(img, border=True):
    """Entfernt den Hintergrund vom Rand her, mit weicher Kante. border = weißer Aufkleber-Rand wie bei den Comic-Bausteinen.
    Füllt das Ding das ganze Bild, wird es eine Bildkarte mit Rahmen. None = das Bild ist leer."""
    img = img.convert("RGB")
    w, h = img.size
    edge = sorted([img.getpixel((x, y)) for x in range(0, w, 8) for y in (0, h - 1)]
                  + [img.getpixel((x, y)) for y in range(0, h, 8) for x in (0, w - 1)], key=sum)
    back = edge[len(edge) // 2]
    r, g, b = ImageChops.difference(img, Image.new("RGB", img.size, back)).split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    # 0 = Hintergrundfarbe, 255 = Ding. Ein Rahmen außen herum verbindet alle Randstücke.
    colored = max(back) - min(back) > 60
    flat = ImageOps.expand(diff.point(lambda v: 0 if v < (70 if colored else 26) else 255), 1, 0)
    ImageDraw.floodfill(flat, (0, 0), 128)
    if colored:         # farbiger Grund ist auch in Lücken eindeutig
        flat = flat.point(lambda v: 128 if v == 0 else v)
        img = _despill(img, back)
    mask = flat.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MedianFilter(5))
    box = mask.getbbox()
    share = mask.histogram()[255] / (w * h)
    if not box or share < 0.02 or max(ImageStat.Stat(img).stddev) < 8:
        return None
    if share > 0.85:
        return ImageOps.expand(ImageOps.expand(img, 26, "white"), 10, "#1b1b1b").convert("RGBA")
    # Kante einen Bildpunkt nach innen, sonst bleibt ein heller Saum
    soft = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    pad = 14
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad))
    alpha = ImageOps.expand(soft, pad, 0)
    if border:
        white = ImageOps.expand(mask, pad, 0).filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(1))
        out.paste(Image.new("RGBA", out.size, "white"), (0, 0), white)
        out.putalpha(white)
        out.paste(ImageOps.expand(img, pad, "white"), (0, 0), alpha)
    else:
        out = ImageOps.expand(img, pad, "white").convert("RGBA")
        out.putalpha(alpha)
    return out.crop(out.getchannel("A").getbbox())


def _despill(img, back):
    """Nimmt den Farbstich des Hintergrunds von den Kanten: Der Kanal des Grundes darf die anderen nicht überstrahlen."""
    bands = list(img.split())
    k = back.index(max(back))
    a, b = (bands[i] for i in range(3) if i != k)
    bands[k] = ImageChops.darker(bands[k], ImageChops.lighter(a, b))
    return Image.merge("RGB", bands)


def wanted(plan):
    """Alle Beschreibungen in der Reihenfolge der Geschichte, jede nur einmal."""
    return list(dict.fromkeys(s["show"] for s in plan["scenes"] if s.get("show")))


def _words(what):
    """-> (Hauptwort, alle wichtigen Wörter): "pair of glasses made of wood" und "wood glasses" sind dasselbe."""
    words = [w if w.endswith("ss") else w.rstrip("s") for w in re.findall(r"[\w'-]+", what.lower()) if w not in FILLER]
    front = re.split(r",|\b(?:made|with|without|in|on|at|under|from|full|cut|for|and)\b", re.sub(r"^.*?\b(?:pair|piece|set)s? of ", "", what.lower()))[0]
    head = [w if w.endswith("ss") else w.rstrip("s") for w in re.findall(r"[\w'-]+", front.split(" of ")[0]) if w not in FILLER]
    return (head or words or [""])[-1], frozenset(words)


def similar(a, b):
    """Kann das Bild von a notfalls auch b zeigen? Gleiches Hauptwort, eins nur genauer beschrieben, gleicher Zustand."""
    (ha, wa), (hb, wb) = _words(a), _words(b)
    return ha == hb and (wa <= wb or wb <= wa) and not (wa ^ wb) & STATE


def ranked(plan):
    """Die Dinge nach Wichtigkeit: oft gezeigt und allein im Bild zuerst, dann gleichmäßig über die Story verteilt."""
    at, weight = {}, {}
    for i, s in enumerate(plan["scenes"]):
        if s.get("show"):
            at.setdefault(s["show"], []).append(i)
            weight[s["show"]] = weight.get(s["show"], 0) + (1 if s.get("actors") else 2)
    out, left = [], list(at)
    while left:
        shown = [i for w in out for i in at[w]]
        best = max(left, key=lambda w: (weight[w] / (2 if any(similar(o, w) for o in out) else 1),
                                        min((abs(i - at[w][0]) for i in shown), default=0)))
        out.append(best)
        left.remove(best)
    return out


def model_on_disk(cfg):
    """Liegt das Bild-Modell im ComfyUI-Ordner? None = der Ordner ist nicht bekannt."""
    from . import setup
    code = setup.comfy_code(comfy.settings(cfg)["dir"])
    name = cfg["global"].get("comfy_checkpoint", MODEL)
    return any(os.path.isfile(os.path.join(d, name)) for d in setup._model_dirs(code, "checkpoints")) if code else None


def _has_model(name):
    info = visuals._comfy_json("/object_info/CheckpointLoaderSimple")
    return name in info["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]


def draw(plan, style, cfg, base, log=print, tick=None):
    """-> {Beschreibung: PNG}. tick(Text, Anteil) für die Anzeige, darf zum Abbrechen eine Ausnahme werfen."""
    if not cfg["global"].get("draw_things"):      # aus heißt ganz aus, auch keine Bilder von früher
        if wanted(plan):
            log("    „Eigene Bilder zeichnen“ ist aus, das Video zeigt stattdessen die Figuren")
        return {}
    folder = os.path.join(base, "cache", "things")
    os.makedirs(folder, exist_ok=True)
    look = styles.STYLES.get(style, {})
    paths = {w: os.path.join(folder, _key(prompt(w, style)) + ".png") for w in wanted(plan)}
    first = {}      # gleiche Dinge mit anderen Worten bekommen dasselbe Bild, ein schon fertiges zuerst
    for w in sorted(paths, key=lambda w: not os.path.exists(paths[w])):
        first.setdefault(_words(w)[1], w)
    paths = {w: paths[first[_words(w)[1]]] if not os.path.exists(p) else p for w, p in paths.items()}
    merged = {**plan, "scenes": [{**s, "show": first[_words(s["show"])[1]]} if s.get("show") else s for s in plan["scenes"]]}
    todo = [w for w in ranked(merged) if not os.path.exists(paths[w])]
    if len(todo) > LIMIT:
        log(f"    {len(todo)} Dinge zu zeichnen, die {LIMIT} wichtigsten davon werden gemacht")
        todo = todo[:LIMIT]
    if todo:
        g = cfg["global"]
        model = g.get("comfy_checkpoint", MODEL)
        flow = os.path.join(base, g.get("comfy_image_workflow", "workflows/flux_schnell_image.json"))
        visuals.COMFY_URL = comfy.settings(cfg)["url"]
        say = tick or (lambda label, part: None)
        say("Bild-Modell startet", 0)
        try:
            if model_on_disk(cfg) is False:      # ComfyUI gar nicht erst starten
                raise RuntimeError(NO_MODEL)
            with comfy.need(cfg, base, log):
                if not _has_model(model):
                    raise RuntimeError(NO_MODEL)
                begin, per = time.time(), 0      # per = Sekunden pro Bild, das erste zählt nicht mit (lädt das Modell)
                for i, what in enumerate(todo):
                    t0 = time.time()
                    if i == 1:
                        begin = t0
                    elif i > 1:
                        per = (t0 - begin) / (i - 1)
                    total = len(todo)
                    if per:
                        total = min(total, max(AT_LEAST, i + int((BUDGET - (t0 - begin)) / per)))
                    if i >= total:
                        log(f"    Zeit fürs Zeichnen ist um, {len(todo) - i} weniger wichtige Dinge bleiben weg")
                        break

                    def waiting(i=i, t0=t0, per=per, total=total):
                        rest = per * (total - i) - (time.time() - t0)
                        say(f"Bild {i + 1} von {total} wird gezeichnet" + (f", noch {_about(rest)}" if per else ""), i / total)
                    waiting()
                    raw = paths[what] + ".raw"
                    visuals.comfy_run(flow, {"%PROMPT%": prompt(what, style), "%SEED%": int(_key(what.split(",")[0])[:8], 16), "%WIDTH%": SIZE,
                                             "%HEIGHT%": SIZE, "%CKPT%": model}, raw, timeout=300, tick=waiting)
                    with Image.open(raw) as img:
                        cut = cutout(img, look.get("thing_border", True))
                    os.remove(raw)
                    if not cut:
                        log(f"    Leeres Bild weggelassen: {what}")
                        continue
                    cut.save(paths[what] + ".tmp", "PNG")
                    os.replace(paths[what] + ".tmp", paths[what])
                    log(f"    Gezeichnet: {what} ({time.time() - t0:.0f} s)")
        except (OSError, RuntimeError, LookupError, ValueError, TypeError, http.client.HTTPException) as e:     # Video entsteht trotzdem
            log(f"    Eigene Bilder gehen gerade nicht: {e}")
            log("    Das Video zeigt dort stattdessen die Figuren.")
    done = {w: p for w, p in paths.items() if os.path.exists(p)}
    for w in paths:       # nicht gezeichnet: lieber ein ähnliches Bild als gar keins
        near = next((o for o in done if similar(o, w)), None)
        if w not in done and near:
            done[w] = done[near]
    return done


def _about(seconds):
    return f"etwa {round(seconds / 60)} Min." if seconds >= 90 else "etwa 1 Min." if seconds >= 40 else "unter 1 Min."


def attach(scenes, images, cast, folder, url):
    """Kopiert die Bilder neben das Video und trägt sie in die Szenen ein. Fehlt ein Bild, darf keine Szene leer sein."""
    import shutil
    used, last = {}, next((s["show"] for s in scenes if s.get("show") in images), "")
    for sc in scenes:
        what = sc.pop("show", "")
        if what and what not in images and not sc["actors"]:     # Erklärvideo mit mehr als LIMIT Dingen: voriges Bild behalten
            what = last
        if what and what not in images and len(sc["actors"]) == 1 and sc.get("item", "none") == "none":
            sc["actors"][0]["x"] = 0        # der Platz für das Ding bleibt sonst leer
        if what in images:
            last = what
            img = images[what]
            if img not in used:
                used[img] = f"thing_{len(used)}.png"
                shutil.copyfile(img, os.path.join(folder, used[img]))
            with Image.open(img) as im:
                sc["shown"] = {"src": f"{url}/{used[img]}", "w": im.width, "h": im.height, "move": sc.get("show_move", "none")}
        elif not sc["actors"] and sc.get("item", "none") == "none":
            sc["actors"] = [{"id": next(iter(cast)), "x": 0, "size": "close", "body": "Explaining", "face": "Calm", "face2": "Awe",
                             "anim": "idle", "anim2": "none", "talk": False, "flip": False, "enter": "none"}]
        sc.pop("show_move", None)
