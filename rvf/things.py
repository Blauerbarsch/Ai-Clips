"""Zeichnet Dinge, für die es keinen fertigen Baustein gibt (Fahrrad aus Schlamm, Rakete, Triebwerk im Schnitt …).

Der Szenenplan beschreibt so ein Ding in wenigen englischen Wörtern (scene["show"]). Das Bild-Modell in ComfyUI zeichnet es im
Look des gewählten Stils vor weißem Grund, cutout() stellt es frei, und cartoon/src/shown.tsx bewegt es im Video.
Alles läuft lokal. Jedes Bild wird nur einmal gezeichnet und danach aus cache/things genommen.
Ohne ComfyUI oder Bild-Modell kommen häufige Dinge aus dem festen Vorrat (stock.py), sonst stehen dort die Figuren."""
import hashlib
import http.client
import io
import os
import re
import time

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat

from . import comfy, llm, stock, styles, visuals

LIMIT = 40          # höchstens so viele neue Bilder pro Story …
BUDGET = 180        # … und höchstens so viele Sekunden Zeichnen (ohne Laden des Modells). Schnelle Rechner schaffen alles.
AT_LEAST = 8        # so viele entstehen auch auf langsamen Rechnern
GOOD = 3            # Note 0 bis 10 vom Sprachmodell, ab der ein Bild ins Video darf. 6 war zu streng, gute Bilder fielen weg
DRAWN = {"cartoon", "fruit", "pov", "stick", "paper", "shadow"}     # hier passt der feste Vorrat (stock.py) genau zum Look
CHECK = 4           # Stand von Bildauftrag und Prüfung: höher zählen, dann wird alles neu gezeichnet und aussortiertes neu versucht
ASK = ("What single object do you see in this picture? Answer with 1 to 6 words, for example: glass of water. "
       "The white area and the outline around it are only paper, do not mention them and never answer sticker. "
       "If nobody could tell what it is, answer: unclear shape.")
MATCH = """Drawings were ordered for a video, and somebody who did not know the orders wrote down what the drawings show.
You get lines: number | ordered | seen. Answer each with one line: number | mark. Mark from 0 to 10:
10 = the same thing, also with another name or less detail. 7 = looks almost the same, viewers will take it for the ordered thing
(ordered pile of coal, seen pile of black rocks). 3 = same material or part, but another thing (ordered glass tube, seen drinking glass).
0 = something else."""
FILLER = {"a", "an", "the", "of", "made", "from", "out", "pair", "piece", "set", "single", "simple", "plain", "one", "some",
          "dark", "clear", "cloudy", "dull", "brittle", "shiny"}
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
    # Kleine Dinge sind erlaubt, im Video werden sie groß gezeigt. Nur Krümel und leere Bilder fallen weg.
    if not box or max(box[2] - box[0], box[3] - box[1]) < w * 0.12 or share < 0.002 or max(ImageStat.Stat(img.crop((box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6))).stddev) < 8:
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
            missing = [w for w in wanted(plan) if not stock.find(w)]
            log(f"    „Eigene Bilder zeichnen“ ist aus, {len(wanted(plan)) - len(missing)} von {len(wanted(plan))} Dingen kommen aus dem festen Vorrat"
                + (", nicht zu sehen: " + ", ".join(missing) if missing else ""))
        return {}
    folder = os.path.join(base, "cache", "things")
    os.makedirs(folder, exist_ok=True)
    look = styles.STYLES.get(style, {})
    paths = {w: os.path.join(folder, _key(f"{CHECK}|{cfg['global'].get('comfy_checkpoint', MODEL)}|{prompt(w, style)}") + ".png")
             for w in wanted(plan) if not (style in DRAWN and stock.plain(w))}      # was der Vorrat genau zeigt, muss niemand zeichnen
    first = {}      # gleiche Dinge mit anderen Worten bekommen dasselbe Bild, ein schon fertiges zuerst
    for w in sorted(paths, key=lambda w: not os.path.exists(paths[w])):
        first.setdefault(_words(w)[1], w)
    paths = {w: paths[first[_words(w)[1]]] if not os.path.exists(p) else p for w, p in paths.items()}
    merged = {**plan, "scenes": [{**s, "show": first[_words(s["show"])[1]]} for s in plan["scenes"] if s.get("show") in paths]}
    # .no = beide Entwürfe waren schon einmal unbrauchbar
    todo = [w for w in ranked(merged) if not os.path.exists(paths[w]) and not os.path.exists(paths[w] + ".no")]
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
        # Zwei Entwürfe pro Ding: erst alle genau beschrieben, dann alle mit dem einfachen Namen. Der bessere kommt ins Video.
        names, drafts = plan.get("names") or {}, {}
        jobs = [(w, w) for w in todo] + [(w, names[w]) for w in todo if names.get(w, w) != w]
        try:
            if model_on_disk(cfg) is False:      # ComfyUI gar nicht erst starten
                raise RuntimeError(NO_MODEL)
            with comfy.need(cfg, base, log):
                if not _has_model(model):
                    raise RuntimeError(NO_MODEL)
                begin, per = time.time(), 0      # per = Sekunden pro Bild, das erste zählt nicht mit (lädt das Modell)
                for i, (what, text) in enumerate(jobs):
                    t0 = time.time()
                    if i == 1:
                        begin = t0
                    elif i > 1:
                        per = (t0 - begin) / (i - 1)
                    total = len(jobs)
                    if per:
                        total = min(total, max(AT_LEAST, i + int((BUDGET - (t0 - begin)) / per)))
                    if i >= total:
                        log(f"    Zeit fürs Zeichnen ist um, {len(jobs) - i} weniger wichtige Entwürfe bleiben weg")
                        break

                    def waiting(i=i, t0=t0, per=per, total=total):
                        rest = per * (total - i) - (time.time() - t0)
                        say(f"Bild {i + 1} von {total} wird gezeichnet" + (f", noch {_about(rest)}" if per else ""), i / total)
                    waiting()
                    raw, draft = paths[what] + ".raw", f"{paths[what]}.{int(i >= len(todo))}"
                    visuals.comfy_run(flow, {"%PROMPT%": prompt(text, style), "%SEED%": int(_key(what.split(",")[0])[:8], 16), "%WIDTH%": SIZE,
                                             "%HEIGHT%": SIZE, "%CKPT%": model}, raw, timeout=300, tick=waiting)
                    with Image.open(raw) as img:
                        cut = cutout(img, look.get("thing_border", True))
                    os.remove(raw)
                    if not cut:
                        log(f"    Leeres Bild weggelassen: {text}")
                        continue
                    cut.save(draft, "PNG")
                    drafts.setdefault(what, []).append(draft)
                    log(f"    Gezeichnet: {text} ({time.time() - t0:.0f} s)")
        except (OSError, RuntimeError, LookupError, ValueError, TypeError, http.client.HTTPException) as e:     # Video entsteht trotzdem
            log(f"    Eigene Bilder gehen gerade nicht: {e}")
            log("    Das Video zeigt dort stattdessen die Figuren.")
        _choose(drafts, names, paths, log, say)
    # Fehlt ein Bild, zeigt das Video den Vorrat oder die Figur, nie ein ähnliches Ding oder einen anderen Zustand
    return {w: p for w, p in paths.items() if os.path.exists(p)}


def _choose(drafts, names, paths, log, say):
    """Das Sprachmodell sieht sich die Entwürfe an. Der beste wird behalten, unkenntliche kommen nicht ins Video."""
    try:
        if not drafts:
            return
        llm.require(None, lambda: say("Bilder werden geprüft", 0.99))      # ein beendetes Sprachmodell startet wieder
        if not llm.can_see():
            log("    Das Sprachmodell kann keine Bilder ansehen, die Bilder werden ungeprüft verwendet")
            for what, files in drafts.items():
                os.replace(files[0], paths[what])
            return
        try:                    # ein ComfyUI, das weiterläuft, soll den Grafikspeicher hergeben
            visuals._comfy_json("/free", {"unload_models": True, "free_memory": True})
        except (OSError, ValueError, http.client.HTTPException):
            pass
        seen = []
        for i, (what, files) in enumerate(drafts.items()):
            def asking(i=i):
                say(f"Bild {i + 1} von {len(drafts)} wird geprüft", 0.99)
            asking()
            seen += [(what, f, _seen(f, asking)) for f in files]
        marks = _marks([(names.get(w, w), text) for w, _, text in seen], asking)
        for i, (what, file, text) in enumerate(seen):       # „Fahrrad“ statt „Fahrrad aus Schlamm“: noch einmal genau hinsehen
            if marks[i] < GOOD and _rather(file, names.get(what, what), text, asking):
                marks[i] = GOOD
        for what in drafts:
            rated = [(mark, f, text) for (w, f, text), mark in zip(seen, marks) if w == what]
            # gut genug reicht beim ersten: So sehen alle Zustände eines Dings gleich aus
            mark, best, _ = rated[0] if rated[0][0] >= 8 else max(rated, key=lambda r: r[0])
            log(f"    Geprüft: {what}: " + ", ".join(f"„{text}“ {m}/10" for m, _, text in rated) + ("" if mark >= GOOD else ", kommt nicht ins Video"))
            if mark >= GOOD:
                os.replace(best, paths[what])
            else:
                open(paths[what] + ".no", "w").close()
        llm.unload(log)
    except llm.LLMError as e:
        log(f"    Bilder konnten nicht geprüft werden: {e}")
        for what, files in drafts.items():
            if os.path.exists(files[0]) and not os.path.exists(paths[what] + ".no"):
                os.replace(files[0], paths[what])
    finally:
        for f in (f for files in drafts.values() for f in files):
            if os.path.exists(f):
                os.remove(f)


def _picture(file):
    with Image.open(file) as im:
        im.thumbnail((448, 448))
        card = Image.new("RGB", (512, 512), "white")         # auf Weiß, sonst hält das Modell den weißen Rand für einen Aufkleber
        card.paste(im, ((512 - im.width) // 2, (512 - im.height) // 2), im)
    out = io.BytesIO()
    card.save(out, "PNG")
    return [out.getvalue()]


def _rather(file, name, text, tick):
    """Beschreibt der bestellte Name das Bild besser als das, was das Modell zuerst gesehen hat?"""
    return llm.chat("You look at a picture and answer with one letter.", f"Which words describe this picture better?\nA: {text}\nB: {name}\n"
                    "Answer only A or B.", max_tokens=5, temperature=0, images=_picture(file), cancelled=tick).strip()[:1].upper() == "B"


def _seen(file, tick):
    """Was zeigt das Bild? Das Modell erfährt nicht, was es sein soll, sonst sieht es zu gern das Gewünschte."""
    text = llm.chat("You look at a picture and name the object in it in plain words.", ASK, max_tokens=24, temperature=0, images=_picture(file), cancelled=tick)
    if "{" in text:      # Werkzeug-Aufruf statt Antwort
        raise llm.LLMError("Das Sprachmodell beschreibt das Bild nicht")
    return " ".join(re.sub(r"[|\n.]", " ", text).split())[:80]


def _marks(pairs, tick):
    """[(bestellt, gesehen)] -> Noten 0 bis 10."""
    marks = {}
    for a in range(0, len(pairs), 30):
        lines = "\n".join(f"{i + 1} | {pairs[i][0]} | {pairs[i][1]}" for i in range(a, min(a + 30, len(pairs))))
        for n, mark in re.findall(r"^\D*(\d+)\s*\|\D*(\d+)", llm.chat(MATCH, lines, max_tokens=400, temperature=0, cancelled=tick), re.M):
            marks[int(n) - 1] = min(10, int(mark))
    return [marks.get(i, 0) for i in range(len(pairs))]


def _about(seconds):
    return f"etwa {round(seconds / 60)} Min." if seconds >= 90 else "etwa 1 Min." if seconds >= 40 else "unter 1 Min."


def attach(scenes, images, cast, folder, url):
    """Trägt in die Szenen ein, was zu sehen ist: das eigene Bild, sonst das Ding aus dem festen Vorrat, sonst die Figur.
    Nur Erklärvideos ohne Figuren behalten dann das vorige Ding."""
    import shutil
    used = {}

    def picture(what):
        img = images.get(what)
        if not img:
            got = stock.find(what) if what else None
            return {**got, "w": 460, "h": 460} if got else None
        if img not in used:
            used[img] = f"thing_{len(used)}.png"
            shutil.copyfile(img, os.path.join(folder, used[img]))
        with Image.open(img) as im:
            return {"src": f"{url}/{used[img]}", "w": im.width, "h": im.height}

    only = not any(s["actors"] for s in scenes)
    last = next((p for p in (picture(s.get("show")) for s in scenes) if p), None) if only else None
    for sc in scenes:
        what = sc.pop("show", "")
        shown = picture(what) or (last if what else None)
        if shown:
            last = shown if only else None
            sc["shown"] = {**shown, "move": sc.get("show_move", "none")}
        elif not sc["actors"] and sc.get("item", "none") == "none":
            sc["actors"] = [{"id": next(iter(cast)), "x": 0, "size": "close", "body": "Explaining", "face": "Calm", "face2": "Awe",
                             "anim": "idle", "anim2": "none", "talk": False, "flip": False, "enter": "none"}]
        elif what and len(sc["actors"]) == 1 and sc.get("item", "none") == "none":
            sc["actors"][0]["x"] = 0        # der Platz für das Ding bleibt sonst leer
        sc.pop("show_move", None)
