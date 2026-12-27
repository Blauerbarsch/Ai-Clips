"""Drehplan für den Stil „Film“: Das Sprachmodell wählt für jeden Satz Ort, Handlung, Kamera und Requisite aus festen Listen.

Was die Wörter bedeuten, steht in blender/film/ (orte.py, spiel.py, drehen.py). tests/test_film.py prüft, dass beide Seiten
dieselben Listen kennen. Ohne Sprachmodell entsteht ein einfacher Plan aus Stichwörtern."""
import re

from . import lang as langs
from . import planner

PLACES = ["hallway", "porch", "street", "bedroom", "living", "kitchen", "office", "store", "corridor", "cellar", "restaurant", "forest", "park"]
TIMES = ["day", "evening", "night"]
ACTS = ["stand", "talk", "walk", "leave", "run", "flee", "sneak", "knock", "open", "lock", "peek", "listen", "freeze", "turn", "shiver", "cry",
        "laugh", "wave", "point", "hold", "read", "give", "phone", "sit", "sleep", "wake", "look_up", "look_around", "stare", "hide", "kneel",
        "fall", "cheer", "shrug", "think", "whisper", "grab", "push", "hug", "argue", "eat", "work", "dance", "crossed"]
FEELS = ["calm", "happy", "sad", "scared", "shocked", "angry", "creepy", "suspicious", "tired", "proud"]
CAMERAS = ["wide", "medium", "face", "push_in", "low", "high", "behind", "side", "thing", "peephole"]
THINGS = ["note", "letter", "phone", "photo", "doll", "flashlight", "box", "bag", "sign", "knife", "money", "ring", "gift", "cake", "food",
          "coffee", "laptop", "trophy", "key", "skull", "bomb", "heart"]
EVENTS = ["knock", "handle", "door_opens", "lights_out", "flicker", "thunder"]
WRITABLE = ("note", "letter", "phone", "box", "sign")
DOOR = ("open", "lock", "peek", "listen")
CARRY = {"hold": "note", "read": "letter", "give": "gift", "eat": "food"}      # braucht ein Ding in der Hand, sonst dieses
MOVING = {"walk": "stand", "leave": None, "run": "look_around", "flee": None, "sneak": "listen", "fall": None, "wake": None, "open": None, "turn": "stare"}

WOMEN = ("woman", "girl", "oldwoman")
KINDS = ["man", "woman", "boy", "girl", "oldman", "oldwoman", "shadow"]
HAIR = ["short", "messy", "long", "bun", "braids", "curly", "spiky", "bald", "cap", "scarf", "mohawk"]
HAIR_COLORS = ["brown", "black", "blond", "red", "gray", "white", "blue", "pink"]
SKIN = ["light", "pale", "tan", "brown", "dark"]
COLORS = ["blue", "red", "green", "yellow", "orange", "purple", "pink", "white", "gray", "black", "brown", "teal"]
MOODS = ["tense", "eerie", "funny", "sad", "warm"]

HEAD = {"type": "object", "properties": {
    "mood": {"type": "string", "enum": MOODS},
    "cast": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "kind": {"type": "string", "enum": KINDS}, "hair": {"type": "string", "enum": HAIR},
        "hair_color": {"type": "string", "enum": HAIR_COLORS}, "skin": {"type": "string", "enum": SKIN},
        "color": {"type": "string", "enum": COLORS}},
        "required": ["id", "kind", "hair", "hair_color", "skin", "color"], "additionalProperties": False}}},
    "required": ["mood", "cast"], "additionalProperties": False}

SYSTEM = f"""You are the director of short animated 3D films for TikTok. A narrator tells a story, and every sentence must be SEEN as a
real action in a real place. The viewer should understand the story with the sound off. You choose from fixed lists.
The main character tells the story ("I") and has the id "me". Give everybody else a short id: mom, boss, neighbor.
kind shadow = a pitch-black figure with glowing eyes, only for something unknown or evil. Look-alikes get the same looks.
- mood: tense (conflict, revenge, danger), eerie (creepy, mystery), funny, sad, warm
- PLACES: hallway (inside the house at the front door, with stairs), porch (outside in front of the front door), street, bedroom, living
  (living room), kitchen, office, store (shop, supermarket), corridor (long hall with many doors: school, hospital, hotel), cellar,
  restaurant (café, bar), forest, park (garden, playground, meadow)
- TIME: {", ".join(TIMES)}
- CAMERA: wide (whole scene), medium, face (big close-up, for feelings), push_in (slowly closer, for realisations), low (from below, makes
  somebody threatening), high (from above, makes somebody small), behind (over the back), side, thing (close-up of the object),
  peephole (what one sees through the spyhole in the front door: the person standing outside)
- ACTIONS: {", ".join(ACTS)}.
  knock = knocks at the front door from outside (porch). open, lock, peek, listen = at the front door, inside (hallway). peek = looks through
  the spyhole. freeze = jumps in fright. turn = stands with the back to us and slowly turns around. stare = stands still and tilts the head,
  very creepy. hold = shows the object to us, read = looks at it. work = busy with the hands. leave, flee = away, walk, run = towards us.
  crossed = folded arms.
- FEELINGS: {", ".join(FEELS)}. creepy = wide fixed smile
- OBJECTS: {", ".join(THINGS)}. note, letter, phone, box and sign can carry a text of at most 24 characters in "quotes".
- EVENTS: knock (somebody knocks, the door shakes), handle (the door handle moves by itself), door_opens, lights_out, flicker, thunder
Rules:
- Show what the sentence SAYS, literally and concretely. "He took my parking space" = he stands proud, I argue. Never a person who just
  stands and talks when something happens. Use stand and talk only when nothing else fits.
- Two people in one picture whenever the sentence is about two people. Let the other one react.
- Change the camera with every shot: after wide comes face, low, side, behind or thing. wide only when a new place begins.
- A sentence in quotation marks: show the person who SAYS it with talk or whisper, also when that person is on the phone.
- The place stays the same until the story moves. The time only changes when the story says so. Scary stories play at night.
- The first sentence is the title: show the strongest picture of the story there.
- When something written is important (a message, a rule, a name), show it as object with that text.
- The last sentence gets the picture people remember."""

LINES = """Write exactly one line per sentence, in order, nothing else. Format:
number | PLACE TIME | SHOT | SHOT
- One SHOT for a very short sentence (up to 5 words), otherwise two SHOTS: first the action, then the next step or the reaction.
- SHOT = CAMERA: who ACTION FEELING + who ACTION FEELING; OBJECT "text"; EVENT
  one to three characters joined with +, or - when only the object or the door should be seen. OBJECT and EVENT may be left out.
  The object is in the hands of the first character.
Example:
3 | bedroom night | high: me sleep calm | face: me wake scared; ; thunder
4 | hallway night | wide: me sneak scared | medium: -; ; knock
5 | hallway night | peephole: mom shiver sad
6 | street day | side: boss give proud + me stand happy; money | thing: me read shocked; letter "You are fired"
7 | office day | low: boss argue angry + me shrug calm"""


def _known(text, allowed):
    """Bekannte Wörter in der Reihenfolge, in der sie im Text stehen."""
    return [w for w in re.findall(r"[a-z_]+", text.lower().replace("look around", "look_around").replace("look up", "look_up").replace("push in", "push_in"))
            if w in allowed]


OTHER = {"take": "grab", "takes": "grab", "receive": "grab", "say": "talk", "speak": "talk", "shout": "argue", "scream": "argue", "look": "look_around", "search": "look_around",
         "call": "phone", "jump": "cheer", "drive": "sit", "write": "work", "cook": "work", "count": "point", "enter": "walk", "smile": "stand"}
SAME = {"grin": "happy", "smile": "happy", "nervous": "scared", "afraid": "scared", "surprised": "shocked", "furious": "angry", "confused": "suspicious", "worried": "scared"}


def _shot(text, cast):
    """„face: mom stare creepy + me freeze scared; note "HILFE"; knock“ -> Einstellung"""
    said = re.search(r'["“„«](.*?)["”“»]', text)
    text = re.sub(r'["“„«].*?["”“»]', " ", text)
    cam, _, rest = text.partition(":") if ":" in text else ("", "", text)
    who, *more = rest.split(";")
    more = " ".join(more)
    ids, actors = {c.lower(): c for c in cast}, []
    marks = [m for m in re.finditer(r"[\w-]+", who) if m[0].lower() in ids]
    more = more if marks else who + " " + more
    for m, after in zip(marks, marks[1:] + [None]):
        part = who[m.end():after.start() if after else None]
        if not _known(part, ACTS):
            part = re.sub(r"[a-z]+", lambda w: OTHER.get(w[0], w[0]), part.lower(), count=1) if re.search("[a-z]", part.lower()) else part
        for word, feel in SAME.items():
            part = re.sub(rf"\b{word}\w*", feel, part, flags=re.I)
        actors.append({"id": ids[m[0].lower()], "act": (_known(part, ACTS) or ["stand"])[0], "feel": (_known(part, FEELS) or ["calm"])[0]})
    return {"camera": (_known(cam, CAMERAS) or [""])[0], "actors": actors, "thing": (_known(more, THINGS) or [""])[0],
            "text": said[1].strip() if said else "", "event": (_known(more, EVENTS) or [""])[0]}


def _scene(i, fields, cast):
    where, shots = fields[0], [f for f in fields[1:] if f.strip(" -")][:2]
    return {"first_sentence": i, "last_sentence": i, "place": (_known(where, PLACES) or [""])[0], "time": (_known(where, TIMES) or [""])[0],
            "shots": [_shot(f, cast) for f in shots]}


def _fix_scene(sc, cast):
    """Macht jede Szene drehbar, auch wenn das Modell sich nicht ganz an die Listen hält."""
    ids, shots = list(cast), []
    for s in sc.get("shots") or [{}]:
        actors = []
        for a in s.get("actors", [])[:3]:
            who = a.get("id") if a.get("id") in cast else None
            if who and who not in [x["id"] for x in actors]:
                actors.append({"id": who, "act": a["act"] if a.get("act") in ACTS else "stand", "feel": a["feel"] if a.get("feel") in FEELS else "calm"})
        thing, event = s.get("thing") if s.get("thing") in THINGS else "", s.get("event") if s.get("event") in EVENTS else ""
        cam = s.get("camera") if s.get("camera") in CAMERAS else ""
        if not actors and not thing and event not in ("knock", "handle", "door_opens"):
            actors = [{"id": ids[0], "act": "stand", "feel": "calm"}]
        if actors:
            first = actors[0]
            if first["act"] in CARRY and not thing:
                thing = CARRY[first["act"]]
            if first["act"] == "phone":
                thing = "phone"
            if first["act"] in DOOR:
                thing = ""
            elif thing and first["act"] in ("stand", "talk", "think", "work", "crossed", "point"):
                first["act"] = "hold"
        if cam == "thing" and not thing:
            cam = "face"
        if cam == "peephole":           # zu sehen ist, wer draußen steht, nie der Erzähler selbst
            others = [a for a in actors if a["id"] != "me"]
            actors, cam = (others[:1], cam) if others else (actors, "medium")
        text = " ".join(str(s.get("text") or "").split())[:28] if thing in WRITABLE else ""
        if thing == "note" and not text:
            thing = "letter"
        shots.append({"camera": cam or ("medium", "face")[len(shots) % 2], "actors": actors, "thing": thing, "text": text, "event": event})
    return {"first_sentence": sc.get("first_sentence", 0), "last_sentence": sc.get("last_sentence", 0),
            "place": sc.get("place") if sc.get("place") in PLACES else "", "time": sc.get("time") if sc.get("time") in TIMES else "", "shots": shots}


def _fresh(shot, before):
    """Nie zweimal dieselbe Kamera, und Totale, Halbnah und Gesicht höchstens in jeder dritten Einstellung. Wer Angst hat, wird klein gezeigt,
    wer droht, von unten."""
    cam = shot["camera"]
    if cam in ("thing", "peephole") or cam not in before[-1:] and (cam not in before[-2:] or cam not in ("wide", "medium", "face")):
        return cam
    feel = shot["actors"][0]["feel"] if shot["actors"] else "calm"
    near = ["face", "push_in"] if cam in ("face", "push_in") else []
    order = near + (["low", "side", "push_in"] if feel in ("angry", "creepy", "proud", "happy") else ["high", "push_in", "side"]) + ["medium", "face", "wide"]
    return next(c for c in order if c not in before[-2:])


def _connect(plan):
    """Fehlende Orte und Zeiten vom Satz davor übernehmen, Handlungen an der Tür dorthin legen, keine Kamera zweimal hintereinander."""
    place = next((s["place"] for s in plan["scenes"] if s["place"]), "living")
    time = next((s["time"] for s in plan["scenes"] if s["time"]), "night" if plan.get("mood") == "eerie" else "day")
    last, held, texts = [], None, {}
    for s in reversed(plan["scenes"]):
        for shot in s["shots"]:
            if shot["text"]:
                texts[shot["thing"]] = shot["text"]
    for s in plan["scenes"]:
        done = {}
        place, time = s["place"] or place, s["time"] or time
        s.update(place=place, time=time)
        for shot in s["shots"]:
            if not shot["actors"] and shot["thing"] and held and held[0] == shot["thing"]:       # Nahaufnahme von etwas, das gerade jemand hält
                shot["actors"] = [{**held[1], "act": "hold"}]
            for a in shot["actors"]:                                 # im selben Satz kommt niemand zweimal an oder dreht sich zweimal um
                if a["act"] in MOVING and done.get(a["id"]) == a["act"]:
                    a["act"] = MOVING[a["act"]] or "stand"
                done[a["id"]] = a["act"]
            held = (shot["thing"], shot["actors"][0]) if shot["thing"] and shot["actors"] else held
            acts = [a["act"] for a in shot["actors"]]
            here = place
            home = place in ("hallway", "porch", "living", "bedroom", "kitchen", "cellar")
            if home and any(a in ("open", "lock", "peek") for a in acts) or place == "porch" and "listen" in acts or not acts and shot["event"] in ("knock", "handle", "door_opens"):
                here = "hallway"
            elif "knock" in acts and place in ("hallway", "street", "living"):
                here = "porch"
            shot["place"] = here
            shot["camera"] = _fresh(shot, last)
            last.append(shot["camera"])
            if shot["thing"] in WRITABLE:                            # derselbe Zettel trägt überall denselben Text
                shot["text"] = shot["text"] or texts.get(shot["thing"], "")
    return plan


# ---------------------------------------------------------------- Einfacher Plan ohne Sprachmodell
PLACE_WORDS = [("office", r"\b(büro|arbeit|chef|kolleg\w*|meeting|office|work|boss|cowork\w*)"), ("store", r"\b(laden|supermarkt|kasse|store|shop|supermarket)"),
               ("kitchen", r"\b(küche|kühlschrank|koch\w*|kitchen|fridge|cook\w*)"), ("bedroom", r"\b(bett|schlafzimmer|schlaf\w*|aufgewacht|bed|bedroom|asleep|woke)"),
               ("cellar", r"\b(keller|cellar|basement)"), ("restaurant", r"\b(restaurant|café|kellner\w*|bar\b|waiter|waitress)"),
               ("corridor", r"\b(schule|krankenhaus|hotel|flure?n?\b|school|hospital|hallway)"), ("forest", r"\b(wald|forest|woods)"),
               ("park", r"\b(park\b|garten|wiese|garden|yard)"), ("hallway", r"\b(haustür|klopf\w*|klingel\w*|front door|knock\w*|doorbell)"),
               ("street", r"\b(straße|auto|draußen|stadt|street|car|outside|town)"), ("living", r"\b(wohnzimmer|sofa|wohnung|zuhause|living room|couch|home)")]
ACT_WORDS = [("knock", "scared", r"\b(klopf\w*|knock\w*)"), ("phone", "calm", r"\b(anruf\w*|rief .* an|telefon\w*|called|phone)"), ("run", "scared", r"\b(rannte?|lief|ran|running)"),
             ("cry", "sad", r"\b(wein\w*|heul\w*|tränen|cry|cried|tears)"), ("laugh", "happy", r"\b(lach\w*|laugh\w*)"), ("argue", "angry", r"\b(schrie|brüll\w*|wütend|yell\w*|scream\w*|angry|furious)"),
             ("read", "shocked", r"\b(brief|zettel|nachricht|letter|note|message|email)"), ("sleep", "calm", r"\b(schlaf\w*|schlief|sleep\w*|asleep)"),
             ("freeze", "scared", r"\b(plötzlich|angst|erschr\w*|suddenly|afraid|scared)"), ("give", "happy", r"\b(gab|schenk\w*|gave|gift)"),
             ("cheer", "happy", r"\b(gewonnen|endlich|jubel\w*|won|finally)"), ("walk", "calm", r"\b(ging|kam|lief|went|walked|came)"), ("think", "suspicious", r"\b(dachte|fragte mich|thought|wondered)")]
FILL = [("look_around", "suspicious"), ("think", "calm"), ("talk", "calm"), ("shrug", "calm"), ("crossed", "suspicious"), ("walk", "calm")]


def fallback(title, sentences):
    texts = [title] + sentences
    whole = " ".join(texts).lower()
    dark = len(re.findall(r"\b(nachts?|dunkel\w*|gruselig\w*|night|dark|creepy)\b", whole)) > 0
    cast = {"me": dict(kind="man", hair="messy", hair_color="brown", skin="light", color="blue"),
            "other": dict(kind="woman", hair="long", hair_color="red", skin="light", color="red")}
    scenes = []
    for i, t in enumerate(texts):
        low = t.lower()
        place = next((p for p, pat in PLACE_WORDS if re.search(pat, low)), "")
        act, feel = next(((a, f) for a, f, pat in ACT_WORDS if re.search(pat, low)), FILL[i % len(FILL)])
        actors = [{"id": "me", "act": act, "feel": feel}]
        if re.search(r"\b(er|sie|ihr|ihm|he|she|him|her|they)\b", low):
            actors.append({"id": "other", "act": "stand", "feel": "suspicious"})
        scenes.append(_fix_scene({"first_sentence": i, "last_sentence": i, "place": place, "shots": [
            {"camera": ("wide", "medium", "low")[i % 3], "actors": actors}, {"camera": "face", "actors": [{"id": "me", "act": "stand", "feel": feel}]}]}, cast))
    return {"mood": "eerie" if dark else "tense", "cast": cast, "scenes": scenes}


def plan(title, sentences, prof, log=print, tick=None, progress=None):
    """Drehplan mit einer Szene je Satz (Titel = Satz 0). Ohne Modell der einfache Plan (Merker „fallback“)."""
    lang = langs.detect(" ".join([title] + sentences))
    system = SYSTEM + (f"\n- The story is in {langs.LLM_NAMES[lang]}. Texts on objects are in {langs.LLM_NAMES[lang]} too, everything else stays English."
                       if lang != "en" else "")
    res = planner.plan(title, sentences, prof, system, HEAD, {}, _fix_scene, fallback(title, sentences), log, tick, progress, lines=(LINES, _scene, 1))
    return _connect(res)


# ---------------------------------------------------------------- Aus Sätzen werden Einstellungen mit Zeiten
SHORT, LONG = 1.1, 2.4          # Sekunden: kürzer wird nicht geschnitten, länger soll kein Bild stehen


def shots(plan, starts, end):
    """starts = {Satz: Beginn in s}, end = Ende des Teils. -> Einstellungen ohne Lücke, je mit t0 und dur."""
    marks, out = [], []
    for s in plan["scenes"]:
        ids = [i for i in range(s["first_sentence"], s["last_sentence"] + 1) if i in starts]
        if ids:
            marks.append((starts[ids[0]], s))
    marks.sort(key=lambda m: m[0])
    for k, (t, s) in enumerate(marks):
        t = 0.0 if k == 0 else t
        d = (marks[k + 1][0] if k + 1 < len(marks) else end) - t
        todo = list(s["shots"])[:max(1, int(d / SHORT))]
        while len(todo) < min(4, d / LONG):
            todo.append(_more(todo[-1]))
        for j, shot in enumerate(todo):
            out.append({**shot, "time": s["time"], "t0": t + d * j / len(todo), "dur": d / len(todo), "sentence": s["first_sentence"]})
    if out and out[0]["event"] == "lights_out":     # das erste Bild ist das Vorschaubild: nie im Dunkeln
        out[0]["event"] = "flicker"
    for i, s in enumerate(out):
        s["nr"], s["id"], s["spin"] = i, f"{i:03d}", (0, 42, -36, 20, -58, 60, -18)[s["sentence"] % 7]
        s["actors"] = [{**a, "look": plan["cast"][a["id"]], "nr": list(plan["cast"]).index(a["id"]), "talk": a["act"] in ("talk", "argue", "whisper", "phone")} for a in s["actors"]]
    return out


def _more(shot):
    """Lange Sätze bekommen einen weiteren Schnitt: gleiche Szene, andere Kamera. Wer angekommen ist, läuft nicht noch einmal."""
    actors = [{**a, "act": MOVING.get(a["act"], a["act"]) or "stand"} for a in shot["actors"]]
    cam = "thing" if shot["thing"] and shot["camera"] != "thing" else {"face": "medium", "peephole": "peephole"}.get(shot["camera"], "face")
    if not actors:
        cam = {"medium": "wide", "wide": "medium", "thing": "thing"}.get(shot["camera"], "medium")
    elif len(actors) > 1 and cam == "face" and not shot["thing"]:           # Gegenschnitt auf den anderen
        actors = actors[::-1]
    if shot["place"] == "hallway" and any(a["act"] == "open" for a in shot["actors"]):
        actors = [a for a in actors if a["id"] == shot["actors"][0]["id"]]
    return {**shot, "actors": actors, "camera": cam, "event": "" if shot["event"] in ("lights_out", "door_opens") else shot["event"]}


# ---------------------------------------------------------------- Wer spricht einen Satz in wörtlicher Rede?
def speakers(plan, sentences):
    """{Satz: Figur} für Sätze, die ganz in Anführungszeichen stehen und nicht vom Erzähler kommen. Satz 1 = erster nach dem Titel."""
    out, inside = {}, False
    for i, text in enumerate(sentences, 1):
        text = text.strip()
        opens = inside or bool(re.match(r'["“„«»]', text))
        n = len(re.findall(r'["“”„«»]', text))
        inside = (n + inside) % 2 == 1
        whole = opens and (inside or bool(re.search(r'["“”«»][.!?…]?$', text))) and n <= 2
        scene = next((s for s in plan["scenes"] if s["first_sentence"] <= i <= s["last_sentence"]), None)
        if whole and scene:
            acting = [a for s in scene["shots"] for a in s["actors"] if a["id"] != "me"]
            mine = [a for s in scene["shots"] for a in s["actors"] if a["id"] == "me" and a["act"] in ("talk", "argue", "whisper", "phone")]
            speaks = [a for a in acting if a["act"] in ("talk", "argue", "whisper", "phone")] or ([] if mine else acting)
            if speaks:
                out[i] = speaks[0]["id"]
    return out
