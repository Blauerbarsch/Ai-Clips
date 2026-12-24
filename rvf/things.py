"""Zeichnet Dinge, für die es keinen fertigen Baustein gibt (Fahrrad aus Schlamm, Rakete, Triebwerk im Schnitt …).

Der Szenenplan beschreibt so ein Ding in wenigen englischen Wörtern (scene["show"]). Das Bild-Modell in ComfyUI zeichnet es im
Look des gewählten Stils vor weißem Grund, cutout() stellt es frei, und cartoon/src/shown.tsx bewegt es im Video.
Alles läuft lokal. Jedes Bild wird nur einmal gezeichnet und danach aus cache/things genommen.
Ohne ComfyUI oder Bild-Modell entsteht das Video trotzdem, dann stehen dort wie früher die Figuren."""
import hashlib
import http.client
import os
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from . import comfy, styles, visuals

LIMIT = 24          # höchstens so viele neue Bilder pro Story, damit eine lange Story nicht ewig braucht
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
    Klappt das Freistellen nicht (Ding füllt das Bild oder ist weg), wird es eine Bildkarte mit Rahmen."""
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
    if not box or not 0.02 < share < 0.85:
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
    todo = [w for w, p in paths.items() if not os.path.exists(p)]
    if len(todo) > LIMIT:
        log(f"    {len(todo)} Dinge zu zeichnen, die ersten {LIMIT} davon werden gemacht")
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
                for i, what in enumerate(todo):
                    say(f"Bild {i + 1} von {len(todo)} wird gezeichnet", i / len(todo))
                    raw = paths[what] + ".raw"
                    visuals.comfy_run(flow, {"%PROMPT%": prompt(what, style), "%SEED%": int(_key(what)[:8], 16), "%WIDTH%": SIZE,
                                             "%HEIGHT%": SIZE, "%CKPT%": model}, raw, timeout=300)
                    with Image.open(raw) as img:
                        cutout(img, look.get("thing_border", True)).save(paths[what] + ".tmp", "PNG")
                    os.replace(paths[what] + ".tmp", paths[what])
                    os.remove(raw)
                    log(f"    Gezeichnet: {what}")
        except (OSError, RuntimeError, LookupError, ValueError, TypeError, http.client.HTTPException) as e:     # Video entsteht trotzdem
            log(f"    Eigene Bilder gehen gerade nicht: {e}")
            log("    Das Video zeigt dort stattdessen die Figuren.")
    return {w: p for w, p in paths.items() if os.path.exists(p)}


def attach(scenes, images, cast, folder, url):
    """Kopiert die Bilder neben das Video und trägt sie in die Szenen ein. Fehlt ein Bild, darf keine Szene leer sein."""
    import shutil
    used, last = {}, next((s["show"] for s in scenes if s.get("show") in images), "")
    for sc in scenes:
        what = sc.pop("show", "")
        if what and what not in images and not sc["actors"]:     # Erklärvideo mit mehr als LIMIT Dingen: voriges Bild behalten
            what = last
        if what in images:
            last = what
            if what not in used:
                used[what] = f"thing_{len(used)}.png"
                shutil.copyfile(images[what], os.path.join(folder, used[what]))
            with Image.open(images[what]) as im:
                sc["shown"] = {"src": f"{url}/{used[what]}", "w": im.width, "h": im.height, "move": sc.get("show_move", "none")}
        elif not sc["actors"] and sc.get("item", "none") == "none":
            sc["actors"] = [{"id": next(iter(cast)), "x": 0, "size": "close", "body": "Explaining", "face": "Calm", "face2": "Awe",
                             "anim": "idle", "anim2": "none", "talk": False, "flip": False, "enter": "none"}]
        sc.pop("show_move", None)
