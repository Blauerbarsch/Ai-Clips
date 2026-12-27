"""Drehplan für den Stil „Film“: Das Sprachmodell wählt für jeden Satz Ort, Handlung, Kamera und Requisite aus festen Listen.

Was die Wörter bedeuten, steht in blender/film/ (orte.py, spiel.py, drehen.py). tests/test_film.py prüft, dass beide Seiten
dieselben Listen kennen. Ohne Sprachmodell entsteht ein einfacher Plan aus Stichwörtern."""
import re

from . import lang as langs
from . import planner

PLACES = ["hallway", "porch", "street", "bedroom", "living", "kitchen", "office", "store", "mall", "corridor", "cellar", "restaurant", "forest", "park"]
TIMES = ["day", "evening", "night"]
ACTS = ["stand", "talk", "walk", "leave", "run", "flee", "sneak", "knock", "open", "lock", "peek", "listen", "freeze", "turn", "shiver", "cry",
        "laugh", "wave", "point", "hold", "read", "give", "phone", "sit", "sleep", "wake", "look_up", "look_around", "stare", "hide", "kneel",
        "fall", "cheer", "shrug", "think", "whisper", "grab", "push", "hug", "argue", "eat", "work", "dance", "crossed", "count"]
FEELS = ["calm", "happy", "sad", "scared", "shocked", "angry", "creepy", "suspicious", "tired", "proud"]
CAMERAS = ["wide", "medium", "face", "push_in", "low", "high", "behind", "side", "thing", "peephole", "group"]
THINGS = ["note", "letter", "phone", "photo", "doll", "flashlight", "box", "bag", "sign", "knife", "money", "ring", "gift", "cake", "food",
          "coffee", "laptop", "trophy", "key", "skull", "bomb", "heart"]
EVENTS = ["knock", "handle", "door_opens", "lights_out", "flicker", "thunder"]
GROUPS = ["mannequin", "doll", "person", "child", "shadow", "dog", "cat", "rat", "spider", "bird", "car", "chair", "table", "candle", "bottle", "clock", "book",
          "grave", "balloon", "door", "picture", "pumpkin", "egg", "plant", "suitcase", "box", "bag", "gift", "cake", "skull", "bomb", "trophy", "money", "phone", "clown", "pizza"]
WRITABLE = ("note", "letter", "phone", "box", "sign")
DOOR = ("open", "lock", "peek", "listen")
CARRY = {"hold": "note", "read": "letter", "give": "gift", "eat": "food"}      # braucht ein Ding in der Hand, sonst dieses
MOVING = {"walk": "stand", "leave": None, "run": "look_around", "flee": None, "sneak": "listen", "fall": None, "wake": None, "open": None, "turn": "stare"}

WOMEN = ("woman", "girl", "oldwoman")
KINDS = ["man", "woman", "boy", "girl", "oldman", "oldwoman", "shadow", "mannequin", "doll"]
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
kind mannequin = a shop-window dummy without a face, kind doll = a rag doll with button eyes: only when such a thing comes ALIVE and acts.
- mood: tense (conflict, revenge, danger), eerie (creepy, mystery), funny, sad, warm
- PLACES: hallway (inside the house at the front door, with stairs), porch (outside in front of the front door), street, bedroom, living
  (living room), kitchen, office, store (supermarket, small shop), mall (department store with clothes), corridor (long hall with many doors: school, hospital, hotel), cellar,
  restaurant (café, bar), forest, park (garden, playground, meadow)
- TIME: {", ".join(TIMES)}
- CAMERA: wide (whole scene), medium, face (big close-up, for feelings), push_in (slowly closer, for realisations), low (from below, makes
  somebody threatening), high (from above, makes somebody small), behind (over the back), side, thing (close-up of the object),
  peephole (what one sees through the spyhole in the front door: the person standing outside), group (everything that THERE names)
- ACTIONS: {", ".join(ACTS)}.
  knock = knocks at the front door from outside (porch). open, lock, peek, listen = at the front door, inside (hallway). peek = looks through
  the spyhole. freeze = jumps in fright. turn = stands with the back to us and slowly turns around. stare = stands still and tilts the head,
  very creepy. hold = shows the object to us, read = looks at it. work = busy with the hands. leave, flee = away, walk, run = towards us.
  crossed = folded arms. count = points at one after the other and counts, only together with THERE.
- FEELINGS: {", ".join(FEELS)}. creepy = wide fixed smile
- OBJECTS: {", ".join(THINGS)}. note, letter, phone, box and sign can carry a text of at most 24 characters in "quotes".
- THERE: things, animals or strangers that stand in the place, with their number: 12 mannequin, 1 dog, 3 car, many person.
  Possible: {", ".join(GROUPS)}
- EVENTS: knock (somebody knocks, the door shakes), handle (the door handle moves by itself), door_opens, lights_out, flicker, thunder
Rules:
- Every thing, animal or crowd the sentence talks about must be VISIBLE, in exactly the number the story says: twelve dolls = 12 doll.
  In somebody's hands it is an OBJECT, standing around it belongs to THERE. People with a role in the story are characters, not THERE.
- Show what the sentence SAYS, literally and concretely. "He took my parking space" = he stands proud, I argue. Never a person who just
  stands and talks when something happens. Use stand and talk only when nothing else fits.
- Two people in one picture whenever the sentence is about two people. Let the other one react.
- Change the camera with every shot: after wide comes face, low, side, behind or thing. wide only when a new place begins.
- A sentence in quotation marks: show the person who SAYS it with talk or whisper, also when that person is on the phone.
- Use different places. Inside one building move through its rooms: the talk with the boss is in the office, the phone call in the corridor,
  the discovery in the cellar. More than four sentences in a row in one place are boring, unless the story is locked in one room. The time only changes when the story says so. Scary stories play at night.
- The first sentence is the title: show the strongest picture of the story there.
- When something written is important (a message, a rule, a name), show it as object with that text.
- The last sentence gets the picture people remember."""

LINES = """Write exactly one line per sentence, in order, nothing else. Format:
number | PLACE TIME; THERE | SHOT | SHOT
- THERE is left out when nothing special stands there. It stays in that place for the next sentences, write it again when the number changes.
- One SHOT for a very short sentence (up to 5 words), otherwise two SHOTS: first the action, then the next step or the reaction.
- SHOT = CAMERA: who ACTION FEELING + who ACTION FEELING; OBJECT "text"; EVENT
  one to three characters joined with +, or - when only the object or the door should be seen. OBJECT and EVENT may be left out.
  The object is in the hands of the first character.
Example:
3 | bedroom night | high: me sleep calm | face: me wake scared; ; thunder
4 | hallway night | wide: me sneak scared | medium: -; ; knock
5 | hallway night | peephole: mom shiver sad
6 | street day | side: boss give proud + me stand happy; money | thing: me read shocked; letter "You are fired"
7 | office day | low: boss argue angry + me shrug calm
8 | cellar night; 5 clock | group: me count scared | face: me freeze shocked"""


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
    group = next((g for g in map(_group, re.findall(r"\b\d+\s+[a-z]+|\bmany\s+[a-z]+", who.lower())) if g), None)
    for kind in ("mannequin", "doll", "shadow"):                      # „1 doll stare creepy“: Die Puppe spielt selbst mit und wird zur Figur
        m = re.search(rf"(?:\b(?:1|a|the)\s+)?\b{kind}\b(?=\s+[a-z])", who.lower())
        if m and kind not in cast and _known(who[m.end():].split("+")[0], ACTS):
            cast[kind] = dict(kind=kind, hair="bald", hair_color="brown", skin="pale", color="red")
    group = None if group and group["what"] in cast and group["n"] == 1 else group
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
            "group": group, "text": said[1].strip() if said else "", "event": (_known(more, EVENTS) or [""])[0]}


ALIAS = {"people": "person", "customer": "person", "guest": "person", "stranger": "person", "man": "person", "men": "person", "woman": "person", "women": "person", "crowd": "person",
         "neighbor": "person", "soldier": "person", "child": "child", "children": "child", "kid": "child", "crow": "bird", "raven": "bird", "puppy": "dog", "kitten": "cat", "photo": "picture",
         "painting": "picture", "present": "gift", "teddy": "doll", "dummy": "mannequin", "dummies": "mannequin", "tombstone": "grave", "gravestone": "grave", "mouse": "rat", "mice": "rat", "package": "box"}


def _group(text):
    """„12 mannequin“ -> {"what": "mannequin", "n": 12}. n = 0 heißt: mehrere, die Anzahl steht vielleicht in einem anderen Satz."""
    words = [w for w in re.findall(r"[a-z]+", text.lower())]
    what = next((g for w in words for g in GROUPS if w in (g, g + "s", g + "es") or ALIAS.get(w) == g or ALIAS.get(w.rstrip("s")) == g), None)
    if not what:
        return None
    n = re.search(r"\d+", text)
    return {"what": what, "n": min(int(n[0]), 24) if n else 0 if re.search(r"\b(many|several|some|lots|few)\b", text.lower()) or what + "s" in words else 1}


def _scene(i, fields, cast):
    where, shots = fields[0], [f for f in fields[1:] if f.strip(" -")][:2]
    where, _, there = where.partition(";")
    made = [_shot(f, cast) for f in shots]
    return {"first_sentence": i, "last_sentence": i, "place": (_known(where, PLACES) or [""])[0], "time": (_known(where, TIMES) or [""])[0], "group": _group(there) or next((x["group"] for x in made if x["group"]), None),
            "shots": made}


def _fix_scene(sc, cast):
    """Macht jede Szene drehbar, auch wenn das Modell sich nicht ganz an die Listen hält."""
    ids, shots, group = list(cast), [], sc.get("group") if (sc.get("group") or {}).get("what") in GROUPS else None
    for s in sc.get("shots") or [{}]:
        actors = []
        for a in s.get("actors", [])[:3]:
            who = a.get("id") if a.get("id") in cast else None
            if who and who not in [x["id"] for x in actors]:
                actors.append({"id": who, "act": a["act"] if a.get("act") in ACTS else "stand", "feel": a["feel"] if a.get("feel") in FEELS else "calm"})
        thing, event = s.get("thing") if s.get("thing") in THINGS else "", s.get("event") if s.get("event") in EVENTS else ""
        cam = s.get("camera") if s.get("camera") in CAMERAS else ""
        if not actors and not thing and event not in ("knock", "handle", "door_opens") and not (group and cam in ("group", "wide", "peephole")):
            actors = [{"id": ids[0], "act": "stand", "feel": "suspicious"}]
        if actors:
            first = actors[0]
            if first["act"] in CARRY and not thing:
                thing = CARRY[first["act"]]
            if first["act"] == "phone":
                thing = "phone"
            if first["act"] in DOOR:
                thing = ""
            elif thing and thing != (group or {}).get("what") and first["act"] in ("stand", "talk", "think", "work", "crossed", "point"):
                first["act"] = "hold"
        if cam == "thing" and not thing:
            cam = "face"
        if cam == "peephole":           # zu sehen ist, wer draußen steht, nie der Erzähler selbst
            others = [a for a in actors if a["id"] != "me"]
            actors, cam = (others[:1], cam) if others or group else (actors, "medium")
        if group and thing == group["what"] and cam != "thing" and not (actors and actors[0]["act"] in CARRY):      # steht schon im Raum
            thing = ""
        text = " ".join(str(s.get("text") or "").split())[:28] if thing in WRITABLE else ""
        if thing == "note" and not text:
            thing = "letter"
        shots.append({**({"place": s["place"]} if s.get("place") in PLACES else {}), "camera": cam or ("medium", "face")[len(shots) % 2], "actors": actors, "thing": thing, "text": text, "event": event})
    return {"first_sentence": sc.get("first_sentence", 0), "last_sentence": sc.get("last_sentence", 0),
            "place": sc.get("place") if sc.get("place") in PLACES else "", "time": sc.get("time") if sc.get("time") in TIMES else "", "group": group, "shots": shots}


def _fresh(shot, before):
    """Nie zweimal dieselbe Kamera, und Totale, Halbnah und Gesicht höchstens in jeder dritten Einstellung. Wer Angst hat, wird klein gezeigt,
    wer droht, von unten."""
    cam = shot["camera"]
    if cam in ("thing", "peephole", "group") or cam not in before[-1:] and (cam not in before[-2:] or cam not in ("wide", "medium", "face")):
        return cam
    feel = shot["actors"][0]["feel"] if shot["actors"] else "calm"
    near = ["face", "push_in"] if cam in ("face", "push_in") else []
    order = near + (["low", "side", "push_in"] if feel in ("angry", "creepy", "proud", "happy") else ["high", "push_in", "side"]) + ["medium", "face", "wide"]
    return next(c for c in order if c not in before[-2:])


# ---------------------------------------------------------------- Was der Text nennt, muss zu sehen sein, und zwar so oft, wie er sagt
_ONES = {"zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12, "dreizehn": 13, "vierzehn": 14, "fünfzehn": 15,
         "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19, "zwanzig": 20, "einundzwanzig": 21, "zweiundzwanzig": 22, "dreiundzwanzig": 23, "vierundzwanzig": 24,
         "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
         "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20}
_NUM = r"(?<![\w.,:])(" + "|".join(sorted(_ONES, key=len, reverse=True)) + r"|\d{1,3})(?![\w:]|[.,]\d)"
_UNIT = (r"uhr|jahr\w*|monat\w*|woche\w*|tage?n?|nächte?n?|stunden?|minuten?|sekunden?|mal|euro|dollar|prozent|%|€|\$|meter\w*|kilo\w*|grad|stock\w*|etage\w*|o'?clock|[ap]\.?m\b|years?|months?|weeks?|days?|"
         r"nights?|hours?|minutes?|seconds?|times|percent|bucks|miles?|feet|floors?|degrees|einhalb")
_CHANGE = r"\b(fehl\w*|weg|verschw\w*|mehr|weiter\w*|neue[rs]?|dazu|plötzlich|übrig|another|missing|gone|less|more|new|vanish\w*|disappear\w*|left|extra)\b"
FAMILY = [{"mannequin", "doll"}, {"person", "child", "shadow", "clown"}]
# Wort im Text -> was im Raum steht. (Einzahl, Mehrzahl) auf Deutsch und Englisch, das Ende eines längeren Worts genügt.
NOUNS = {"mannequin": (r"schaufensterpuppe|mannequin", r"schaufensterpuppen|mannequins"), "doll": (r"puppe|doll", r"puppen|dolls"), "dog": (r"hund|dog", r"hunde|hunden|dogs"),
         "cat": (r"katze|kater|cat", r"katzen|cats"), "rat": (r"ratte|rat", r"ratten|rats"), "spider": (r"spinne|spider", r"spinnen|spiders"), "bird": (r"krähe|rabe|crow|raven", r"krähen|raben|vögel|crows|ravens|birds"),
         "car": (r"auto|car", r"autos|cars"), "chair": (r"stuhl|chair", r"stühle|stühlen|chairs"), "candle": (r"kerze|candle", r"kerzen|candles"), "bottle": (r"flasche|bottle", r"flaschen|bottles"),
         "clock": (r"wanduhr|standuhr|clock", r"uhren|clocks"), "grave": (r"grab|grabstein|grave", r"gräber|gräbern|grabsteine|graves|gravestones"), "balloon": (r"luftballon|balloon", r"luftballons|ballons|balloons"),
         "door": (r"(?!)", r"türen|doors"), "picture": (r"gemälde|portrait|painting", r"bilder|gemälde|portraits|paintings"), "pumpkin": (r"kürbis|pumpkin", r"kürbisse|kürbissen|pumpkins"),
         "egg": (r"(?!)", r"eier|eiern|eggs"), "suitcase": (r"koffer|suitcase", r"suitcases"), "box": (r"kiste|karton|paket", r"kisten|kartons|pakete|paketen|boxes|packages"),
         "gift": (r"(?!)", r"geschenke|geschenken|gifts|presents"), "child": (r"(?!)", r"kinder|kindern|children|kids"), "clown": (r"clown", r"clowns"), "pizza": (r"pizza", r"pizzas|pizzen"),
         "skull": (r"schädel|totenkopf|skull", r"totenköpfe|skulls")}


def number(text):
    """Die Anzahl im Satz und ob sie allein steht („Es waren genau zwölf.“). Uhrzeiten, Jahre und Geld zählen nicht."""
    for m in re.finditer(_NUM, text.lower()):
        before, after = text.lower()[:m.start()], text.lower()[m.end():]
        if re.match(rf"\s*(?:{_UNIT})", after) or re.search(r"\b(um|gegen|bis|seit|nummer|zimmer|nr\.?|kapitel|at|until|number|room|chapter|before|after)\s+$", before):
            continue
        n = _ONES.get(m[1]) or int(m[1])
        if 1 < n < 1000:
            return min(n, 24), bool(re.match(r"\s*([.,;:!?…\"“”«»)–-]|$)", after))
    return 0, False


def named(text):
    """Was ein Satz nennt: (Ding, Anzahl), Anzahl 0 = mehrere ohne Zahl. „Keine Puppen“ zählt nicht."""
    low = text.lower()
    for what, (one, many) in NOUNS.items():
        for k, words in enumerate((many, one)):
            m = re.search(rf"(?<!\w)(?:(\w+)\s+)?\w*(?<!\w)(?:{words})(?!\w)" if k else rf"(?<!\w)(?:(\w+)\s+)?(?:\w{{3,}})?(?:{words})(?!\w)", low)
            if m and not re.match(r"kein|nie|no$|not$|without|ohne", m[1] or ""):
                return what, 1 if k else number(low)[0]
    return None


def _same(a, b):
    return a == b or any(a in f and b in f for f in FAMILY)


def _count(plan, texts):
    """Gruppen über die Sätze hinweg: gleiche Anzahl, bis der Text eine andere nennt. Die Zahl aus dem Text gilt immer vor der des Modells."""
    there, seen, whats = {}, [], {(s.get("group") or {}).get("what") for s in plan["scenes"]}
    alive = {c.get("kind") for c in plan["cast"].values()}
    for s in plan["scenes"]:
        text = " ".join(texts[s["first_sentence"]:s["last_sentence"] + 1])
        g, (n, alone), told = s.get("group"), number(text), named(text)
        held = {x["thing"] for x in s["shots"]}
        if s["place"] in ("mall", "store"):                                        # Puppen im Kaufhaus sind Schaufensterpuppen
            told = ("mannequin", told[1]) if told and told[0] == "doll" else told
            g = {**g, "what": "mannequin"} if g and g["what"] == "doll" and g["n"] != 1 else g
        if told and told[0] == "child" and alive & {"boy", "girl"}:                 # die Kinder der Geschichte spielen selbst
            told = None
        old = there.get(s["place"])
        if not g and told and told[0] not in held and not (told[0] in alive and told[1] == 1) and not (old and _same(old["what"], told[0]) and not n):
            g = {"what": told[0], "n": told[1]}
        new = None
        if g:
            new = {"what": g["what"], "n": n or g["n"]}
            if old and _same(old["what"], g["what"]):
                new = {"what": old["what"], "n": n or (g["n"] if g["n"] and re.search(_CHANGE, text.lower()) else old["n"])}
        elif old and n and (alone or len(text.split()) < 5):
            new = {"what": old["what"], "n": n}
        now = new or old
        s["group"] = now = {**now} if now else None
        if now:
            s["told"] = bool(new) and (not old or new["n"] != old["n"] or bool(n))
            s["counts"] = bool(n) and bool(new) or bool(re.search(r"\b(zählten?|gezählt|nachgezählt|counted)\b", text.lower())) and now["n"] != 1
            seen.append(now)
            there[s["place"]] = now
            if now["what"] in ("dog", "cat", "rat", "spider", "bird", "person", "child", "shadow", "car") and now["n"] in (1, 2):      # bleibt nicht für immer
                there.pop(s["place"])
        else:
            s["told"] = s["counts"] = False
        whats.add((now or {}).get("what"))
    if "mannequin" in whats and "doll" not in {g["what"] for g in seen}:      # die lebendige Puppe ist eine von ihnen
        for c in plan["cast"].values():
            c["kind"] = "mannequin" if c.get("kind") == "doll" else c.get("kind")
    for i, g in enumerate(seen):                      # „die Puppen“ vor der ersten Zahl: es sind schon so viele, wie später gezählt werden
        if not g["n"]:
            g["n"] = next((x["n"] for x in seen[i + 1:] if x["n"] and _same(x["what"], g["what"])), 0) or next((x["n"] for x in seen[:i][::-1] if x["n"] and _same(x["what"], g["what"])), 7)
    first = {}
    for s in plan["scenes"]:                          # eins mehr als beim letzten Mal: das eine steht allein vor den anderen
        g = s["group"]
        if g:
            base = first.setdefault((s["place"], g["what"]), g["n"])
            g["extra"] = base >= 3 and g["n"] == base + 1
    start = plan["scenes"][0]                         # der Titel zeigt schon, worum es geht
    later = next((s["group"] for s in plan["scenes"][1:] if s["group"] and s["place"] == start["place"] and s["group"]["n"] >= 3), None)
    if later and not start["group"] and not any(x["thing"] or len(x["actors"]) > 1 for x in start["shots"]):
        start.update(group={**later, "extra": False}, told=True)


def _show(plan):
    """Gruppen in die Einstellungen eintragen: Was der Satz nennt, bekommt ein eigenes Bild, gezählt wird mit Nummern."""
    views = 0
    for s in plan["scenes"]:
        g = s["group"]
        for shot in s["shots"]:
            fits = g and (shot["place"] == s["place"] or shot["camera"] == "peephole")
            shot["group"] = {**g, "tags": False} if fits else None
            if fits and g["extra"] and any(plan["cast"][a["id"]].get("kind") in ("mannequin", "doll") for a in shot["actors"]):      # das eine zu viel spielt gerade selbst
                shot["group"].update(n=g["n"] - 1, extra=False)
            if not fits:
                shot["camera"] = "wide" if shot["camera"] == "group" else shot["camera"]
                for a in shot["actors"]:
                    a["act"] = "point" if a["act"] == "count" else a["act"]
        mine = [x for x in s["shots"] if x["group"]]
        if s["told"] and mine and not any(x["camera"] in ("group", "peephole") for x in mine):
            mine[0]["camera"] = "group"
        for shot in mine:
            if s["counts"] and shot["camera"] == "group" and g["n"] > 1:
                shot["group"]["tags"] = True
                for a in shot["actors"][:1]:
                    if a["act"] in ("stand", "point", "look_around", "talk", "think", "walk", "hold"):
                        a["act"], shot["thing"], shot["text"] = "count", "", ""
            shot["group"] = {"what": g["what"], "n": shot["group"]["n"], "extra": shot["group"]["extra"], "tags": shot["group"]["tags"]}
            if shot["camera"] == "group":                             # jede Gruppenaufnahme sieht anders aus: von links, nur die Dinge ganz nah, von rechts
                shot["group"]["view"] = views % 3
                if views % 3 == 1 and g["n"] > 3 and len(shot["actors"]) < 2 and (len(s["shots"]) > 1 or shot["group"]["tags"]):
                    shot.update(actors=[], thing="", text="")
                views += 1


AWAY = {"boss": "office", "chef": "office", "manager": "office", "doctor": "office", "police": "office", "officer": "office", "mom": "kitchen", "mother": "kitchen", "dad": "living", "father": "living"}
CALL = ("phone", "talk", "whisper", "listen", "stand", "stare", "shiver", "think", "argue", "laugh", "cry", "shrug")


def _elsewhere(plan):
    """Telefonate zeigen beide Seiten: Der andere sitzt an seinem eigenen Ort und hat auch ein Telefon. Der Chef empfängt im Büro."""
    call, met = None, set()
    for s in plan["scenes"]:
        for shot in s["shots"]:
            ids = [a["id"] for a in shot["actors"]]
            other = next((i for i in ids if i in AWAY), None)
            if len(ids) == 1 and shot["actors"][0]["act"] == "phone" and (not call or ids[0] == call[0]):
                call = (ids[0], s["place"], s["first_sentence"])
            elif call and (len(ids) > 1 or s["place"] != call[1] or s["first_sentence"] - call[2] > 5 or ids == [call[0]] and shot["actors"][0]["act"] not in CALL + ("freeze", "look_around")):
                call = None
            elif call and ids and ids[0] != call[0] and shot["actors"][0]["act"] in CALL and plan["cast"][ids[0]].get("kind") not in ("mannequin", "doll", "shadow"):
                away = AWAY.get(ids[0], "living")
                shot["place"] = away if away != s["place"] else "corridor" if away == "office" else "bedroom"
                shot["actors"][0]["act"], shot["thing"], shot["text"] = "phone", "phone", ""
            elif not call and other and other not in met and s["place"] in ("mall", "store", "corridor") and not s["told"] and AWAY[other] == "office":
                shot["place"] = "office"
        if any(x.get("place") == "office" for x in s["shots"]) and not call:       # erstes Treffen: der ganze Satz spielt im Büro
            met.add("boss")
            for x in s["shots"]:
                x["place"] = "office"
        met |= {a["id"] for x in s["shots"] for a in x["actors"]}


def _connect(plan, texts=()):
    """Fehlende Orte und Zeiten vom Satz davor übernehmen, Handlungen an der Tür dorthin legen, keine Kamera zweimal hintereinander."""
    place = next((s["place"] for s in plan["scenes"] if s["place"]), "living")
    time = next((s["time"] for s in plan["scenes"] if s["time"]), "night" if plan.get("mood") == "eerie" else "day")
    last, held, notes = [], None, {}
    for s in reversed(plan["scenes"]):
        for shot in s["shots"]:
            if shot["text"]:
                notes[shot["thing"]] = shot["text"]
    for s in plan["scenes"]:
        place, time = s["place"] or place, s["time"] or time
        s.update(place=place, time=time)
    _count(plan, list(texts) or [""] * (1 + max((s["last_sentence"] for s in plan["scenes"]), default=0)))
    _elsewhere(plan)
    for s in plan["scenes"]:
        done, place = {}, s["place"]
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
            shot["place"] = here if shot.get("place") in (None, place) else shot["place"]
            if shot["thing"] in WRITABLE:                            # derselbe Zettel trägt überall denselben Text
                shot["text"] = shot["text"] or notes.get(shot["thing"], "")
    _show(plan)
    for shot in (x for s in plan["scenes"] for x in s["shots"]):
        shot["camera"] = _fresh(shot, last)
        last.append(shot["camera"])
    return plan


# ---------------------------------------------------------------- Einfacher Plan ohne Sprachmodell
PLACE_WORDS = [("office", r"\b(büro|arbeit|chef|kolleg\w*|meeting|office|work|boss|cowork\w*)"), ("mall", r"\b(kaufhaus\w*|einkaufszentrum|modehaus|mall|department store)"), ("store", r"\b(laden|supermarkt|kasse|store|shop|supermarket)"),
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
    return _connect(res, [title] + sentences)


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
    if (shot.get("group") or {}).get("tags"):
        shot = {**shot, "group": {**shot["group"], "tags": False}}
        actors = [{**a, "act": "look_around" if a["act"] == "count" else a["act"]} for a in actors]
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
