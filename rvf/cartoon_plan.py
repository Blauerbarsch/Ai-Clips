"""Das Sprachmodell plant 2D-Comic-Szenen (Remotion, cartoon/) aus einem festen Baukasten.
Nur bekannte Bausteine sind erlaubt, daher ist jede Szene renderbar.
Ohne Sprachmodell gibt es einen einfachen Ersatzplaner (Stichwörter -> Mimik)."""
import random
import re

from . import lang as langs
from . import llm, planner, stadt, stock
from .scenes import normalize

HAIR = ["Afro", "Bald", "BaldSides", "Bangs", "Bun", "BunCurly", "Buns", "CornRows", "FlatTop", "GrayBun", "GrayMedium",
        "GrayShort", "HatHip", "Hijab", "Long", "LongAfro", "LongBangs", "LongCurly", "Medium", "MediumBangs",
        "MediumLong", "MediumShort", "MediumStraight", "Mohawk", "Pomp", "ShavedSides", "Short", "ShortCurly",
        "ShortMessy", "ShortVolumed", "ShortWavy", "Twists", "Beanie", "Turban"]
SHORT_HAIR = ["Bald", "BaldSides", "FlatTop", "GrayShort", "MediumShort", "Mohawk", "Pomp", "ShavedSides", "Short", "ShortCurly", "ShortMessy",
              "ShortVolumed", "ShortWavy"]
ACCESSORY = ["None", "GlassRoundThick", "GlassButterfly", "GlassAviator", "SunglassWayfarer", "Eyepatch"]
# Arten: Mensch, Mensch im Raumanzug, Roboter, vier Alien-Völker (cartoon/src/space.tsx) und Wikinger (outfit.tsx)
SPECIES = ["human", "astronaut", "robot", "alien_green", "alien_squid", "alien_lizard", "alien_horned", "viking"]
ALIENS = [s for s in SPECIES if s.startswith("alien_")]
# Kleidung, die eine Figur in der ganzen Story behält. plain = Pulli, T-Shirt oder Kapuzenpulli, je nach Figur
OUTFIT = ["plain", "suit", "doctor", "dress"]
FACIAL = ["None", "Goatee", "Full", "MoustacheThin", "Chin", "Handlebars"]
COLORS = ["#ffd54f", "#69f0ae", "#ff8a80", "#b39ddb", "#80deea", "#ffab40", "#f48fb1", "#aed581", "#90caf9", "#fff"]
BODY_FULL = ["ShirtPantsWB", "WalkingWB", "PointingFingerWB", "CrossedArmsWB", "RestingWB", "EasingWB", "BlazerPantsWB",
             "RoboDanceWB", "Doc"]
BODY_CLOSE = ["Shirt", "Hoodie", "Coffee", "Device", "Explaining", "PointingUp", "ArmsCrossed", "Paper", "Gaming",
              "Whatever", "Sweater", "Dress", "BlazerBlackTee", "Killer"]
FACES = ["Calm", "Smile", "SmileBig", "SmileLol", "Cute", "Cheeky", "LoveGrin", "EatingHappy", "Angry", "Rage",
         "VeryAngry", "Serious", "Contempt", "Suspicious", "Fear", "ConcernedFear", "Concerned", "Awe", "Hectic",
         "Tired", "Solemn", "Blank", "EyesClosed", "Driven", "Monster"]
ANIMS = ["idle", "walk", "sneak", "laugh", "shake", "sob", "jump"]
BGS = ["blue", "yellow", "green", "red", "purple", "pink", "teal", "orange", "night", "gray"]
PAST = ["village", "market"]     # frühere Zeiten (gezeichnet in cartoon/src/past.tsx)
NATURE = ["fjord", "sea", "quarry", "forest", "mountains"]
SETTINGS = ["none", "kitchen", "office", "meeting", "door", "home", "outside", "party"] + PAST + NATURE
SPACE = ["bridge", "corridor", "engine", "planet", "space", "station"]
SETTINGS += SPACE
ITEMS = ["none", "lunchbox", "chili", "food", "phone", "money", "heart", "broken_heart", "letter", "laptop", "cake",
         "ring", "trophy", "car", "skull", "gift", "coffee", "bomb", "key", "ship", "console", "laser", "helmet", "planet", "tape", "pizza"]
PARTICLES = ["none", "tears", "confetti", "steam", "sweat", "crumbs"]
MOVES = ["none", "launch", "fly", "drive", "spin", "fall", "shake", "grow", "break"]   # Bewegungen für eigene Bilder (shown.tsx)
SFX = ["none", "boom", "slap", "boing", "scratch", "wahwah", "tada", "ding", "sizzle", "laser", "alarm", "beep",
       "hiss", "warp", "beam"]

ACTOR = {"type": "object", "properties": {
    "id": {"type": "string"}, "x": {"type": "number"},
    "size": {"type": "string", "enum": ["full", "close"]},
    "body": {"type": "string", "enum": BODY_FULL + BODY_CLOSE},
    "face": {"type": "string", "enum": FACES}, "face2": {"type": "string", "enum": ["none"] + FACES},
    "anim": {"type": "string", "enum": ANIMS}, "anim2": {"type": "string", "enum": ["none"] + ANIMS},
    "talk": {"type": "boolean"}, "flip": {"type": "boolean"},
    "enter": {"type": "string", "enum": ["none", "left", "right"]}},
    "required": ["id", "x", "size", "body", "face", "face2", "anim2", "talk"], "additionalProperties": False}
HEAD = {"type": "object", "properties": {
    "cast": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "hair": {"type": "string", "enum": HAIR},
        "color": {"type": "string", "enum": COLORS[:-1]}, "accessory": {"type": "string", "enum": ACCESSORY},
        "facialHair": {"type": "string", "enum": FACIAL}, "species": {"type": "string", "enum": SPECIES},
        "outfit": {"type": "string", "enum": OUTFIT}},
        "required": ["id", "hair", "color", "accessory", "facialHair", "species", "outfit"], "additionalProperties": False}},
    "kind": {"type": "string", "enum": ["story", "explainer"]}, "topic": {"type": "string"},
    "hot_words": {"type": "array", "items": {"type": "string"}}},
    "required": ["kind", "topic", "cast", "hot_words"], "additionalProperties": False}
# Aufbau einer fertigen Szene. Das Modell schreibt sie nicht selbst, sondern Kurzzeilen (LINES).
SCENE = {"type": "object", "properties": {
    "first_sentence": {"type": "integer"}, "last_sentence": {"type": "integer"},
    "bg": {"type": "string", "enum": BGS}, "burst": {"type": "boolean"},
    "setting": {"type": "string", "enum": SETTINGS}, "setting_label": {"type": "string"},
    "actors": {"type": "array", "items": ACTOR},
    "word": {"type": "string"}, "item": {"type": "string", "enum": ITEMS}, "item_label": {"type": "string"},
    "item_x": {"type": "number"}, "bubble_actor": {"type": "string"}, "bubble": {"type": "string"},
    "particles": {"type": "string", "enum": PARTICLES}, "particles_actor": {"type": "string"},
    "show": {"type": "string"}, "show_move": {"type": "string", "enum": MOVES},
    "punch": {"type": "boolean"}, "beat": {"type": "number"}, "beat_sfx": {"type": "string", "enum": SFX}},
    "required": ["first_sentence", "last_sentence", "bg", "burst", "setting", "actors", "word", "item", "bubble",
                 "bubble_actor", "particles", "beat_sfx"],
    "additionalProperties": False}
DEFAULTS = {"burst": False, "setting_label": "", "word": "", "item": "none", "item_label": "", "item_x": 0.55,
            "bubble_actor": "", "bubble": "", "particles": "none", "particles_actor": "", "punch": False, "beat": 0.55,
            "beat_sfx": "none", "show": "", "show_move": "none"}

# Das Modell schreibt pro Satz nur eine kurze Zeile mit den Einfällen. Pose, Platz im Bild, Hintergrund und Zoom ergänzt
# _scene_from_line(). Als JSON mit allen Feldern war jede Szene etwa zehnmal so lang und die Planung entsprechend langsam.
SYSTEM = f"""You direct fast, funny 2D comic cartoons that retell stories for Instagram Reels.
Every scene must have something happening: an expression change, a comic word, an item, a speech bubble, an effect.
Building blocks (use ONLY these):
- cast: hair, colour (a different bright colour per character), accessory, facialHair and species: "human" in normal stories; "astronaut" = human in a space suit; "robot"; aliens: alien_green = cute with
  antennae, alien_squid = tentacles, alien_lizard = scales and frills, alien_horned = horns and a third eye;
  "viking" = horned helmet, fur collar and belt, for every Viking, but not for a modern visitor among them
- outfit: what the character wears in EVERY scene. plain for almost everyone, suit only for bosses, lawyers and the like,
  doctor = white coat, dress = wedding or party dress. Nobody wears a suit in stories set long ago
- PLACE: {", ".join(SETTINGS)}. door may get a sign: door "HR" (max 4 letters).
  Only for stories set long ago (Middle Ages and similar): village (thatched huts, castle; Middle Ages, not Vikings),
  market (market stall), fjord (Viking longhouses at the water; the home of Vikings).
  In any story: sea (on the deck of a wooden sailing ship), quarry (rocks, blocks of stone), forest, mountains
  Only for sci-fi: bridge (spaceship command deck), corridor (ship hallway), engine (engine room), planet (alien world),
  space (outside among the stars), station (space station hall)
- FACES: {", ".join(FACES)}
- MOVES: {", ".join(ANIMS[1:])}. shake = panic or rage, sob = crying, jump = joy
- ITEM, ready drawings: {", ".join(ITEMS)}.
  Common things have a ready drawing too when you use the plain word: {", ".join(sorted(set(stock.WORDS) - set(ITEMS) - {"horn_helmet", "boat"}))}, longship.
  For ANY other thing write 2 to 7 English words and it gets drawn: bicycle made of mud, burning toaster, rocket engine cut open.
  Name one concrete visible object, with its material or state. Never one bare word when it is part of something:
  flames inside a rocket engine, not fire; empty rocket stage, not rocket. Use exactly the same words when it appears again.
  An item may get a short sticker text: cake "MINE"
- ITEM MOVES, written after the effect: launch (takes off with fire), fly, drive (rolls in), spin, fall, shake, grow, break (falls apart).
  Use one whenever the thing does something: a rocket that rises = launch, a bike that collapses = break
- EFFECT: {", ".join(PARTICLES[1:])} and the sounds {", ".join(SFX[1:])}
Rules:
- Viewers must SEE what is being told. When a sentence is about a thing, show exactly that thing as ITEM, in the state the
  sentence describes: built, wet, broken, on fire. Never show something else instead.
- When someone speaks, put the core of the line in a bubble. Use tears, sweat, steam or confetti for strong emotions.
  Exaggerate emotions.
- The place stays the same until the story moves somewhere else. Then change it: at the quarry write quarry, at sea write sea.
- Sci-fi stories: put EVERY scene in one of the sci-fi places, never in kitchen, office or home, unless it plays on
  Earth. Give aliens and robots the right species, crew members the species astronaut, and use the items ship, console,
  laser, helmet, planet and the sounds laser, alarm, beep, hiss (airlock), warp (ship takes off), beam (teleport).
  Never use sci-fi places, items or species in normal stories. Explainers may use space for
  things that are out in space, and outside for a launch on Earth.
- Some stories have no "I": a narrator tells the viewer what "you" (German: "du") would do. Then the main character is
  the viewer, id "me": show "me" living through it and use bubbles rarely.
- kind: "explainer" if the text explains how a thing works or gives facts about it (rockets, volcanoes, money), "story" if
  something happens to people. topic: the main thing in 1 to 4 words, in English (space rocket).
- Explainers have NO characters: who is always -, and every line has an ITEM that shows what the sentence explains: the
  thing itself, one of its parts, the thing cut open, or something it is compared with.
- hot_words: 5 to 12 important words of the story that should be highlighted in the subtitles."""

LINES = """Write exactly one line per sentence, in order, nothing else. Format:
number | PLACE | who FACE>FACE MOVE + who FACE | ITEM | COMIC WORD | who: speech bubble | EFFECT
- PLACE = exactly one. who = character id, 1 or 2 per line, joined with +, or - when only the ITEM should fill the picture.
  FACE>FACE = expression before and after the gag. MOVE is optional. Show two characters whenever the sentence is
  about two people, let others react to the main one.
- COMIC WORD = funny sound word, max 9 letters (YOINK!, SLAP!, NOPE!). In about every second line.
- speech bubble = max 26 characters, only when a character really says something. In about every third line.
- Write - for an empty field. Vary faces, words and effects from line to line.
Example:
4 | kitchen | me Smile>Rage shake + anna Cheeky | cake "MINE" | YOINK! | - | steam boom
5 | kitchen | anna Cute>SmileLol laugh | - | - | anna: It was so good! | -
6 | outside | - | bicycle made of mud | PLATSCH! | - | break"""


def plan(title, sentences, prof, log=print, tick=None, progress=None):
    """Szenenplan vom Sprachmodell; ohne Modell der einfache Ersatzplan (Merker "fallback")."""
    simple = fallback(title, sentences)
    text = " ".join([title] + sentences)
    lang, you = langs.detect(text), _to_viewer(text)
    system = SYSTEM + (f"\n- The story is in {langs.LLM_NAMES[lang]}. Write bubbles, comic words, sticker texts and "
                       f"hot_words in {langs.LLM_NAMES[lang]}. The ITEM itself is ALWAYS written in English, for example: "
                       "iron tongs, not Zange."
                       + (" German comic words: WAS?!, MAMPF!, RUMS!, KLATSCH!, AUTSCH!, SCHWUPS!, OH NEIN!, ZACK!" if lang == "de" else "")
                       if lang != "en" else "")
    res = planner.plan(title, sentences, prof, system, HEAD, SCENE, _fix_scene, simple, log, tick, progress,
                       lines=(LINES, lambda i, fields, cast: _moving(_scene_from_line(i, fields, cast, you), ([title] + sentences)[i])))
    _long_ago(res, [title] + sentences)
    stadt.giants(res, [title] + sentences)
    # „Was wäre, wenn du …“ handelt von dir, auch wenn das Modell es für ein Erklärvideo hält
    told = len(re.findall(r"\b(you|du|dich|dir|i|me|ich|mich|mir)\b", text.lower())) > len(sentences) / 3
    return res if told or res.get("kind") != "explainer" else only_things(res)


def _long_ago(plan, texts):
    """Storys aus früheren Zeiten: keine Anzüge, Wikinger in Tracht und am Fjord statt vor einer Burg. Nennt der Satz einen neuen
    Ort, gilt er, bis die Story weiterzieht. Das Modell bleibt sonst gern die ganze Story im Dorf."""
    whole = " ".join(texts).lower()
    if len(re.findall(PAST_STORY, whole)) < 2:
        return plan
    vikings, visitor = len(re.findall(VIKINGS, whole)) >= 2, _to_viewer(whole)
    for name, look in plan["cast"].items():
        look.pop("outfit", None)
        if vikings and look.get("species", "human") == "human" and not (visitor and name == "me"):
            look["species"] = "viking"
        if look.get("species") == "viking":
            if look.get("hair") in ("Beanie", "Turban", "Hijab", "HatHip"):
                look["hair"] = "Long"
            if look.get("hair") in SHORT_HAIR and "facialHair" not in look:
                look["facialHair"] = "Full"
    here = left = None
    for s in plan["scenes"]:
        said = " ".join(texts[s["first_sentence"]:s["last_sentence"] + 1]).lower()
        new, old = next((p for pat, p in PAST_SETS if re.search(pat, said)), None), s["setting"]
        if new and old in PAST + NATURE + ["none", "outside", "home"]:
            here, left = new, old
        elif here and old not in (left, "none", "outside"):
            here = None
        if here and old != "none":
            s["setting"] = here
        if s["item"] == "helmet":           # der Baustein ist ein Raumfahrer-Helm
            s.update(item="none", show="viking helmet" if vikings else "iron helmet")
        if vikings and s["setting"] in ("village", "outside"):
            s["setting"] = "fjord"
    return plan


HURT = r"\b(blut\w*|wunden?|verletz\w*|schmerz\w*|bleed\w*|blood\w*|wound\w*|hurts?|painful)\b"
REACTIONS = ["Calm", "SmileBig", "Awe", "Concerned", "Fear", "Rage", "Solemn", "Suspicious", "Tired"]
ORDERS = 4          # Stand der Anleitung unten: höher zählen, dann werden gespeicherte Pläne neu übersetzt
VISIBLE = r"\b(scratch\w*|crack\w*|rust\w*|fire|burn\w*|flames?|mud\w*|holes?|dent\w*)\b"     # Zustände, die das Bild-Modell richtig zeichnet
DRAWABLE = f"""You prepare orders for an illustrator who draws one single object on an empty white page. The illustrator speaks only
English, does not know the story and takes every word literally.
You get the title of a story and numbered items from its scene plan, each with the sentence it belongs to.
Answer with one line per item, nothing else:
number | object | common name | state
- object: 2 to 8 plain English words for ONE solid thing everybody recognises, with shape, colour and material.
  Scheibe aus Quarz = round flat disc of clear glass. Kohlehaufen = heap of black coal lumps. Zange = pair of black iron pliers.
- common name: the 1 to 3 words a child would say when it sees that picture: pliers, glass disc, pile of coal.
  It must have one meaning only: haystack, not straw (that is a drinking straw); wooden plank, not board; seal animal, not seal.
- First think what the thing really is in this story and at that time, then say how it LOOKS, no rare trade names:
  Glasmacher-Röhre = long thin iron pipe with wooden handle | metal pipe. Keep the material the item names.
  The item decides what is drawn, the sentence only explains it.
- Only one thing, never two combined and nothing wrapped around, lying on or stuck to something else: take the more important one.
- Liquids, glue, resin, powder: draw their container. Harz = small clay jar of honey-coloured resin | jar.
  Not for blood, sweat or tears: those are no object.
- state: only visible damage, 1 to 4 words: broken in two, deep scratches, covered in rust, on fire. Otherwise write -.
- One thing in the story = one object text. When several items are the same thing, only named differently, darker, cloudier or
  damaged, copy object and common name word for word and change only the state.
- A detail that is nothing by itself becomes the whole object with a state: Kratzer im Glas = round flat disc of clear glass | glass disc | deep scratches.
- An object on or in a person becomes the object alone: Brille auf Gesicht = round glasses with wooden frame | glasses.
- If there is no such object (light, colours, moods, ideas, views, worlds, dust, smoke, single dots, blood, places, and people,
  faces or parts of the body without any object), write - as object and name, and as state how the main character feels about
  the sentence, exactly one of: {", ".join(REACTIONS)}. Blood, wounds and pain are always Fear. Example: 7 | - | - | Fear"""


def drawable(plan, texts, log=print, tick=None):
    """Macht aus jedem Ding im Plan einen englischen Bildauftrag. Das Bild-Modell versteht kein Deutsch, und Licht, Farben oder
    Stimmungen kann es nicht als Ding zeichnen. Solche Einträge fallen weg, dann stehen dort die Figuren."""
    todo = {}
    for s in plan["scenes"]:
        if s.get("show"):
            todo.setdefault(s["show"], texts[min(s["first_sentence"], len(texts) - 1)])
    if not todo or plan.get("drawable") == ORDERS:
        return plan
    found, feels, moves, called, names = {}, {}, {}, plan.setdefault("names", {}), list(todo)
    try:
        for a in range(0, len(names), 25):
            part = names[a:a + 25]
            used = list(dict.fromkeys(w.split(",")[0] for w in found.values() if w))
            text = llm.chat(DRAWABLE, f"Story: {texts[0]}\n" + ("Objects so far: " + ", ".join(used) + "\n" if used else "") + "\n"
                            + "\n".join(f"{i + 1} | {w} | {todo[w]}" for i, w in enumerate(part)),
                            max_tokens=len(part) * 45 + 100, temperature=0.2, cancelled=tick)
            for m in re.finditer(r"^[^\w|\n]*(\d+)[^\w|\n]*\|(.*)", text, re.M):
                if 0 < int(m[1]) <= len(part):
                    name, fields = part[int(m[1]) - 1], (m[2].split("|") + ["", ""])[:3]
                    what, simple, state = (_order(f).replace(",", "") for f in fields)
                    if re.search(r"\b(dust|particles?)\b", what):
                        what = ""
                    feels[name] = (_words(fields[2], REACTIONS) or [""])[0]
                    # Kaputtes zeigt die Bewegung im Video, „trüb“ oder „schmelzend“ macht das Bild nur unkenntlich
                    if re.search(r"\b(broken|snapped|shattered)\b", state):
                        moves[name] = "break"
                    state = state if re.search(VISIBLE, state) else ""
                    found[name] = f"{what}, {state}" if what and state else what
                    if what:
                        called[found[name]] = ", ".join(x for x in (simple or what, state) if x)
        plan["drawable"] = ORDERS
    except llm.LLMError as e:
        log(f"    Bildbegriffe fehlen: {e}")
    if langs.detect(" ".join(texts)) == "en":
        found = {**{w: w for w in names}, **found}
    last = "" if any(s["actors"] for s in plan["scenes"]) else next((w for w in found.values() if w), "")
    for s in plan["scenes"]:
        if s.get("show"):
            name = s["show"]
            s["show"] = found.get(name, "")
            if not s["show"]:                    # im Erklärvideo ohne Figuren bleibt das vorige Ding im Bild
                s.update(show=last, show_move="none")
                if not last and s["item"] == "none":
                    _only_people(s, plan, "Fear" if re.search(HURT, texts[min(s["first_sentence"], len(texts) - 1)].lower()) else feels.get(name))
                continue
            if last:
                last = s["show"]
            if name in moves and s.get("show_move", "none") == "none":
                s["show_move"] = moves[name]
    gone = [w for w in names if not found.get(w)]
    if gone:
        log("    Nicht als Bild geeignet: " + ", ".join(gone))
    return plan


def _only_people(s, plan, face):
    """Das Ding fällt weg: Die Figur steht in der Mitte und schaut so, wie es zum Satz passt."""
    if not s["actors"] and plan.get("cast"):
        s["actors"] = [{"id": next(iter(plan["cast"])), "x": 0, "size": "close", "body": "Shirt", "face": "Calm", "face2": "none",
                        "anim": "idle", "anim2": "none", "talk": False, "flip": False, "enter": "none"}]
    if len(s["actors"]) == 1:
        s["actors"][0]["x"] = 0
    if s["actors"] and face:
        s["actors"][0].update(face=face, face2="none")


def _order(text):
    text = " ".join(re.sub(r"[^\w\s,'-]", " ", text).split()).strip(" -,'")
    return "" if not re.search("[a-z]", text, re.I) or re.search("[^\x00-\x7f]", text) else re.sub(r"^(an?|the)\s+", "", text, flags=re.I)[:90]


# Das Modell vergisst die Bewegung oft. Sagt der Satz deutlich, was passiert, kommt sie daher.
HINTS = [("launch", r"\b(hebt ab|abheb\w*|startet|nach oben|in die höhe|lifts? off|takes? off|launch\w*|upwards?)\b"),
         ("break", r"\b(zerbr\w+|zerf[aä]ll\w*|bricht|kaputt|auseinander|falls? apart|breaks?|broke|collaps\w+)\b"),
         ("fall", r"\b(fällt|fiel|stürzt|abgeworfen|falls?|fell|drops?|dropped)\b"), ("drive", r"\b(fährt|fuhr|rollt|drives?|drove|rolls?|rolled)\b"),
         ("spin", r"\b(dreht sich|rotiert|spins?|rotates?)\b"), ("fly", r"\b(fliegt|flog|schwebt|flies|flew|floats?)\b"),
         ("grow", r"\b(wächst|wuchs|immer größer|grows?|grew)\b")]


def _moving(sc, sentence):
    if sc.get("show") and sc.get("show_move", "none") == "none":
        for move, pat in HINTS:
            if re.search(pat, sentence.lower()) and (move != "launch" or re.search(r"rocket|missile|shuttle", sc["show"], re.I)):
                return {**sc, "show_move": move}
    return sc


def only_things(plan):
    """Erklärvideo: keine Figuren, jede Szene zeigt die Sache selbst. Nennt eine Zeile nichts, bleibt das letzte Ding im Bild."""
    last = " ".join(re.sub(r"[^\w\s'-]", " ", str(plan.get("topic") or "")).split())[:90]
    first = next((s for s in plan["scenes"] if s.get("show") or s["item"] != "none"), None)
    if not last and not first:
        return plan
    now = {"show": last} if last else {k: first[k] for k in ("show", "item")}
    for s in plan["scenes"]:
        s.update(actors=[], bubble="", bubble_actor="", particles_actor="", item_x=0.0)
        if s["item"] == "none" and not s.get("show"):
            s.update(now)
        now = {"show": s.get("show", ""), "item": s["item"]}
    return plan


def _to_viewer(text):
    """„Was wäre, wenn du …“: kein Ich-Erzähler, die Hauptfigur ist der Zuschauer."""
    low = text.lower()
    return len(re.findall(r"\b(you|your|du|dich|dir|dein\w*)\b", low)) > 3 * len(re.findall(r"\b(i|my|me|ich|mich|mir|mein\w*)\b", low))


ANGRY = ("Angry", "Rage", "VeryAngry", "Contempt", "Serious", "Monster")
SPACE_BG, HAND_BODY = ("night", "purple", "teal", "gray"), {"phone": "Device", "laptop": "Gaming", "coffee": "Coffee", "letter": "Paper"}


# Naheliegende Wörter, die das Modell statt der Bausteine schreibt
SAME = {"thought": "Suspicious", "thinking": "Suspicious", "confused": "Concerned", "focused": "Driven", "proud": "Cheeky",
        "happy": "SmileBig", "sad": "Solemn", "shocked": "Awe", "surprised": "Awe", "crying": "Hectic", "nervous": "ConcernedFear",
        "scared": "Fear", "computer": "laptop", "car": "car", "present": "gift"}


def _words(text, allowed):
    """Bekannte Bausteine in der Reihenfolge, in der sie im Text stehen. Groß- und Kleinschreibung ist egal."""
    known = {a.lower(): a for a in allowed if a.lower() != "none"}
    found = [known.get(w) or SAME.get(w) for w in re.findall(r"\w+", text.lower())]
    return [w for w in found if w in allowed]


def _label(text):
    m = re.search(r'["“„«](.+?)["”“»]', text)
    return m[1].strip() if m else ""


def _scene_from_line(i, fields, cast, you):
    """„kitchen | me Calm>Rage shake | cake | YOINK! | me: Nein! | steam boom“ -> vollständige Szene."""
    place, who, item, word, bubble, effect = ([f.strip() for f in fields] + [""] * 6)[:6]
    word, bubble = ("" if re.fullmatch(r"\W*|none", t, re.I) else t for t in (word, bubble))
    places = _words(place, SETTINGS) or ["none"]
    setting = places[i // 3 % len(places)]
    what = re.sub(r"^(an?|the)\s+", "", re.sub(r'["“„«].*', "", item).strip(), flags=re.I)
    # „car“ ist ein Baustein, „car made of cheese“ wird eigens gezeichnet (rvf/things.py)
    thing = (_words(what, ITEMS) or ["none"])[0] if len(what.split()) == 1 else "none"
    show = "" if thing != "none" or re.fullmatch(r"\W*|none", what, re.I) else what
    if re.search(r"\bme\b", who) and "me" not in cast:     # im Figurenverzeichnis vergessen, in den Zeilen aber dabei
        free = [c for c in COLORS[:-1] if c not in [x.get("color") for x in cast.values()]] or COLORS
        cast["me"] = {"hair": "ShortMessy", "color": free[0]}
    ids, actors = {c.lower(): c for c in cast}, []
    marks = [m for m in re.finditer(r"[\w-]+", who) if m[0].lower() in ids]
    for m, after in zip(marks, marks[1:] + [None]):
        name, part = ids[m[0].lower()], who[m.end():after.start() if after else None]
        if name in [a["id"] for a in actors]:
            continue
        faces, moves = _words(part, FACES), _words(part, ANIMS)
        move = moves[0] if moves else "idle"
        going = move in ("walk", "sneak")
        actors.append({"id": name, "face": faces[0] if faces else "Calm", "face2": faces[1] if len(faces) > 1 else "none",
                       "anim": move if going else "idle", "anim2": "none" if going or move == "idle" else move,
                       "enter": ("left", "right")[i % 2] if going or i % 5 == 3 else "none"})
    show_move = (_words(effect, MOVES) or ["none"])[0]
    actors = actors[:2] or [] if show or thing != "none" else actors[:2] or [{"id": next(iter(cast)), "face": "Calm", "face2": "Awe", "anim": "idle", "anim2": "none", "enter": "none"}]
    m = re.match(r"\s*([\w-]+)\s*:\s*(.+)", bubble)
    speaker = ids.get(m[1].lower()) if m else None
    bubble = (m[2] if speaker else bubble).strip(' "“”„«»')
    speaker = speaker if speaker in [a["id"] for a in actors] else actors[0]["id"] if actors else ""
    if not actors:
        bubble = ""
    alone, main = len(actors) == 1, next(iter(cast))
    if you and speaker == main and i % 4:       # hier erzählt eine Stimme, der Zuschauer selbst redet selten
        bubble = ""
    if bubble and i % 2:                        # Sprechblase und Comic-Wort zusammen machen das Bild voll
        word = ""
    close = alone and thing == "none" and not show and actors[0]["anim"] == "idle" and actors[0]["anim2"] != "jump" and i % 4 != 2
    for n, a in enumerate(actors):
        mood = a["face2"] if a["face2"] != "none" else a["face"]
        if close:
            body = "ArmsCrossed" if mood in ANGRY else "Whatever" if mood == "Suspicious" else \
                ("Shirt", "Explaining", "Hoodie", "PointingUp", "Sweater")[i % 5]
        elif a["anim"] != "idle":
            body = "WalkingWB"
        elif mood in ANGRY:
            body = ("PointingFingerWB", "CrossedArmsWB")[i % 2]
        else:
            body = ("ShirtPantsWB", "EasingWB", "RestingWB", "BlazerPantsWB")[(i + n) % 4]
        a.update(size="close" if close else "full", body=body, x=0 if close or alone and thing == "none" and not show else (-0.8, 0.8)[n],
                 flip=n == 1, talk=bool(bubble and a["id"] == speaker or a["id"] == main and not you))
    if alone and thing in HAND_BODY and i % 2:       # Gegenstand in der Hand statt daneben
        actors[0].update(size="close", body=HAND_BODY[thing], x=0, anim="idle", enter="none")
        thing = "none"
    fx, sounds = _words(effect, PARTICLES), _words(effect, SFX)
    colors = SPACE_BG if setting in SPACE else BGS[:8]
    return {"first_sentence": i, "last_sentence": i, "bg": colors[i % len(colors)], "burst": bool(word) and i % 2 == 1,
            "setting": "none" if close and i % 3 == 1 else setting, "setting_label": _label(place), "actors": actors,
            "word": word, "item": thing, "show": show, "show_move": show_move, "item_label": _label(item), "item_x": 0.55 if alone else 0.0,
            "bubble": bubble, "bubble_actor": speaker if bubble else "", "particles": fx[0] if fx else "none",
            "particles_actor": speaker, "punch": bool(word), "beat": 0.55,
            "beat_sfx": sounds[0] if sounds else "none"}


def _pick(val, allowed, default):
    return val if val in allowed else default


def _num(val, low, high, default):
    return min(high, max(low, float(val))) if isinstance(val, (int, float)) else default


def _short(text, n):
    """Kürzt an einer Wortgrenze, damit in der Sprechblase kein halbes Wort steht."""
    text = text.strip()
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _fix_scene(sc, cast):
    """Macht jede Szene renderbar, auch wenn ein kleines Modell sich nicht ganz an den Baukasten hält."""
    sc = {**DEFAULTS, **{k: v for k, v in sc.items() if v is not None}}
    ids, actors = list(cast), []
    for a in sc.get("actors", [])[:3]:
        if a.get("id") not in cast or a["id"] in [x["id"] for x in actors]:
            continue
        size = _pick(a.get("size"), ("full", "close"), "full")
        bodies = BODY_FULL if size == "full" else BODY_CLOSE
        actors.append({"id": a["id"], "x": _num(a.get("x"), -1, 1, 0), "size": size,
                       "body": _pick(a.get("body"), bodies, bodies[0]), "face": _pick(a.get("face"), FACES, "Calm"),
                       "face2": _pick(a.get("face2"), FACES, "none"), "anim": _pick(a.get("anim"), ANIMS, "idle"),
                       "anim2": _pick(a.get("anim2"), ANIMS, "none"), "talk": bool(a.get("talk")),
                       "flip": bool(a.get("flip")), "enter": _pick(a.get("enter"), ("left", "right"), "none")})
    sc["show"] = " ".join(re.sub(r"[^\w\s,'-]", " ", str(sc["show"])).split())[:90]
    if not actors and not sc["show"] and _pick(sc["item"], ITEMS, "none") == "none":     # nie ein leeres Bild
        actors = [{"id": ids[0], "x": 0, "size": "close", "body": "Shirt", "face": "Calm", "face2": "Awe",
                   "anim": "idle", "anim2": "none", "talk": True, "flip": False, "enter": "none"}]
    if len(actors) > 1:
        for a in actors:   # „close“ füllt das ganze Bild und geht nur allein
            if a["size"] == "close":
                a.update(size="full", body="ShirtPantsWB")
        actors.sort(key=lambda a: a["x"])
        if min(b["x"] - a["x"] for a, b in zip(actors, actors[1:])) < 0.6:
            for a, x in zip(actors, (-0.8, 0.8) if len(actors) == 2 else (-0.95, 0, 0.95)):
                a["x"] = x
    here = [a["id"] for a in actors] or [""]
    sc.update(actors=actors, bg=_pick(sc.get("bg"), BGS, "blue"), setting=_pick(sc.get("setting"), SETTINGS, "none"),
              setting_label=str(sc["setting_label"])[:7 if sc.get("setting") in SPACE else 4], word=str(sc["word"])[:9], item=_pick(sc["item"], ITEMS, "none"),
              item_label=_short(str(sc["item_label"]), 18), item_x=_num(sc["item_x"], -1, 1, 0.55),
              bubble=_short(str(sc["bubble"]), 26), bubble_actor=_pick(sc["bubble_actor"], here, here[0]),
              particles=_pick(sc["particles"], PARTICLES, "none"),
              particles_actor=_pick(sc["particles_actor"], here, here[0]), beat=_num(sc["beat"], 0, 1, 0.55),
              show_move=_pick(sc["show_move"], MOVES, "none"), beat_sfx=_pick(sc["beat_sfx"], SFX, "none"), burst=bool(sc["burst"]), punch=bool(sc["punch"]))
    if not sc["bubble"]:
        sc["bubble_actor"] = ""
    return {k: v for k, v in sc.items() if k in SCENE["properties"]}


# --- Ersatzplaner ohne KI ---------------------------------------------------------------------------------------
MOODS = [
    (r"\b(laugh|lol|funny|joke|grin)", ("SmileLol", "laugh", "HA HA!", "boing", "none")),
    (r"\b(cry|cried|tears|sob|sad)", ("Hectic", "sob", "WAAAH!", "wahwah", "tears")),
    (r"\b(angry|furious|yell|scream|mad|rage)", ("Rage", "shake", "GRRR!", "boom", "steam")),
    (r"\b(scared|afraid|terrified|fear|creepy|dark)", ("ConcernedFear", "shake", "EEK!", "scratch", "sweat")),
    (r"\b(won|win|happy|finally|celebrat|great|love)", ("SmileBig", "jump", "YES!", "tada", "confetti")),
    (r"\b(shock|suddenly|realiz|what|couldn't believe)", ("Awe", "idle", "WHAT?!", "scratch", "none")),
    (r"\b(boss|manager|hr|work|office)", ("Serious", "idle", "", "none", "none")),
]
ITEM_WORDS = {"phone": "phone", "text": "phone", "money": "money", "paid": "money", "$": "money", "lunch": "lunchbox",
              "food": "food", "pizza": "pizza", "curry": "food", "car": "car", "cake": "cake", "ring": "ring", "letter": "letter",
              "email": "laptop", "laptop": "laptop", "computer": "laptop", "coffee": "coffee", "gift": "gift",
              "key": "key", "love": "heart", "breakup": "broken_heart", "dumped": "broken_heart"}


SET_WORDS = [(r"\b(office|work|boss|manager|hr|coworker|desk|meeting)", "office"),
             (r"\b(kitchen|fridge|lunch|dinner|cook|food)", "kitchen"),
             (r"\b(party|wedding|birthday|celebrat)", "party"),
             (r"\b(street|car|truck|park|parking|outside|driveway|tow)", "outside"),
             (r"\b(home|house|apartment|room|landlord|neighbor|door)", "home")]
IDLE_BEATS = [("Awe", "idle", "WHAT?!", "scratch"), ("Suspicious", "idle", "HMM...", "none"),
              ("Cheeky", "idle", "", "pop"), ("Concerned", "idle", "UH OH", "boing")]


# Deutsch: gleiche Bausteine, deutsche Stichwörter und Comic-Wörter
MOODS_DE = [
    (r"\b(?:ge)?(lach|witz|lustig|grins|kicher)", ("SmileLol", "laugh", "HA HA!", "boing", "none")),
    (r"\b(?:ge)?(wein|heul|geheult|geweint|träne|traurig|schluchz)", ("Hectic", "sob", "BUHUU!", "wahwah", "tears")),
    (r"\b(?:ge)?(wütend|wut|sauer|schrie|brüll|geschrien|zornig|ausgerastet)", ("Rage", "shake", "GRRR!", "boom", "steam")),
    (r"\b(?:ge)?(angst|panik|gruselig|erschrak|erschrocken|dunkel|zitter)", ("ConcernedFear", "shake", "IIIH!", "scratch", "sweat")),
    (r"\b(?:ge)?(gewonnen|gewann|glücklich|endlich|feier|gefeiert|super|liebe)", ("SmileBig", "jump", "JA!", "tada", "confetti")),
    (r"\b(?:ge)?(schock|plötzlich|merkte|bemerkte|fassungslos|unglaublich)", ("Awe", "idle", "WAS?!", "scratch", "none")),
    (r"\b(?:ge)?(chef|büro|arbeit|personalabteilung)", ("Serious", "idle", "", "none", "none")),
]
ITEM_WORDS_DE = {"handy": "phone", "telefon": "phone", "nachricht": "phone", "geld": "money", "euro": "money",
                 "bezahl": "money", "mittagessen": "lunchbox", "brotdose": "lunchbox", "essen": "food", "pizza": "pizza", "auto": "car",
                 "kuchen": "cake", "torte": "cake", "ring": "ring", "brief": "letter", "zettel": "letter",
                 "e-mail": "laptop", "mail": "laptop", "laptop": "laptop", "computer": "laptop", "kaffee": "coffee",
                 "geschenk": "gift", "schlüssel": "key", "verliebt": "heart", "schluss gemacht": "broken_heart"}
SET_WORDS_DE = [(r"\b(büro|arbeit|chef|kolleg|besprechung|schreibtisch)", "office"),
                (r"\b(küche|kühlschrank|mittagessen|abendessen|koch)", "kitchen"),
                (r"\b(party|hochzeit|geburtstag|feier)", "party"),
                (r"\b(straße|auto|parkplatz|park|draußen|einfahrt)", "outside"),
                (r"\b(zuhause|zu hause|haus|wohnung|zimmer|vermieter|nachbar|tür)", "home")]
IDLE_BEATS_DE = [("Awe", "idle", "WAS?!", "scratch"), ("Suspicious", "idle", "HMM...", "none"),
                 ("Cheeky", "idle", "", "pop"), ("Concerned", "idle", "OH OH", "boing")]


# Andere Sprachen: keine Stichwörter, nur Comic-Zeichen, die überall verständlich sind
IDLE_BEATS_ANY = [("Awe", "idle", "?!", "scratch"), ("Suspicious", "idle", "?", "none"), ("Cheeky", "idle", "", "pop"),
                  ("Concerned", "idle", "!!!", "boing"), ("SmileLol", "laugh", "", "none")]


# Weltraum-Storys: Stichwörter in beiden Sprachen, gelten nur, wenn die Story klar im Weltraum spielt
SPACE_STORY = (r"\b(alien|spaceship|starship|spacecraft|galax|galaktisch|astronaut|raumschiff|raumstation|weltraum|weltall|"
               r"space station|outer space|außerirdisch|planet|mars\b|robot|roboter|airlock|luftschleuse)")
SPACE_SETS = [(r"\b(engine|reactor|triebwerk|reaktor|maschinenraum)", "engine"),
              (r"\b(planet|mars|moon|mond|landed|landete|gelandet|crater|krater|desert|wüste)", "planet"),
              (r"\b(outer space|spacewalk|asteroid|vacuum|weltall|weltraum|vakuum|raumanzug|space suit)", "space"),
              (r"\b(station|dock|port|council|hafen|rat\b|market|markt)", "station"),
              (r"\b(corridor|hallway|deck|airlock|door|gang\b|flur|luftschleuse|tür)", "corridor"),
              (r"\b(bridge|captain|commander|crew|ship|brücke|kapitän|kommandant|schiff)", "bridge")]
SPACE_ITEMS = [(r"\b(ship|spaceship|raumschiff|schiff)", "ship"), (r"\b(laser|weapon|waffe|shot|schoss)", "laser"),
               (r"\b(computer|signal|scanner|screen|console|bildschirm|konsole)", "console"),
               (r"\b(helmet|space suit|helm\b|raumanzug)", "helmet"), (r"\b(planet|mars\b|earth|erde\b)", "planet"),
               (r"\b(tape|klebeband)", "tape")]
# Frühere Zeiten: gilt nur, wenn die Story klar dort spielt
PAST_STORY = (r"\b(middle ages|medieval|vikings?\b|fjord|wikinger\w*|peasant|blacksmith|castle|knight|year 1\d{3}\b|in 1[0-6]\d\d\b|mittelalter|bauer\b|bauern\b|schmied|"
              r"burg\b|ritter|jahr 1\d{3}\b)")
# Orte in der Natur, eng gefasst: „ein Schiff bauen“ spielt noch nicht auf dem Meer
NATURE_SETS = [(r"\b(steinbruch|quarry)", "quarry"), (r"\b(auf (hoher|offener|der) see\b|auf dem (offenen )?meer|aufs (offene )?meer|offene[ns]? meer|an bord|segel(n|t|st|te)\b|"
                r"at sea|open sea|on board|on the (open )?ocean|sail(s|ed|ing)? (out|across|on|to|away))", "sea"),
               (r"\b(im|in den|durch den|zum|am) wald\b|\b(in|into|through|to) the (woods|forest)", "forest"),
               (r"\b(im gebirge|in den bergen|in die berge|auf (den|dem|einen) (berg|gipfel)|(in|into|to) the mountains|(up|on) the mountain)", "mountains"),
               (r"\bfjord", "fjord")]
PAST_SETS = NATURE_SETS + [
             (r"\b(market|merchant|markt|händler)", "market"),
             (r"\b(village|castle|baker|blacksmith|peasant|dorf|burg\b|bäcker|schmied|bauer)", "village")]
VIKINGS = r"\b(vikings?\b|wikinger)"
SPACE_SFX = {"laser": "laser", "console": "beep", "ship": "warp"}


def fallback(title, sentences):
    """Ohne KI: Stimmung, Gegenstand, Ort und Sprechblasen per Stichwort. Schlichter als der KI-Plan."""
    lang = langs.detect(" ".join([title] + sentences))
    de, known = lang == "de", lang in ("de", "en")
    moods, item_words, set_words, idle_beats = ((MOODS_DE, ITEM_WORDS_DE, SET_WORDS_DE, IDLE_BEATS_DE) if de else
                                                (MOODS, ITEM_WORDS, SET_WORDS, IDLE_BEATS) if known else
                                                ([], {}, [], IDLE_BEATS_ANY))
    they_re, me_re = ((r"\b(er|sie|ihm|ihn|ihr|ihnen|sein|seine)\b", r"\b(ich|mir|mich|mein|meine|meinen|wir)\b") if de
                      else (r"\b(he|she|they|his|her|him|them)\b", r"\b(i|me|my|we)\b"))
    rnd = random.Random(len(title) * 31 + len(sentences))
    cast = {"me": {"hair": rnd.choice(["Long", "Bun", "MediumShort", "ShortMessy"]), "color": "#ffd54f"},
            "them": {"hair": rnd.choice(["ShortMessy", "Afro", "BaldSides", "LongCurly"]), "color": "#69f0ae"}}
    if rnd.random() < 0.5:
        cast["them"]["facialHair"] = "Goatee"
    space = len(re.findall(SPACE_STORY, " ".join([title] + sentences).lower())) >= 2
    if space:
        text = " ".join([title] + sentences).lower()
        cast["me"]["species"] = "astronaut"
        cast["them"] = {"hair": "Bald", "color": "#b39ddb", "species": rnd.choice(ALIENS) if re.search(
            r"\b(alien|außerirdisch)", text) else "robot" if re.search(r"\brobot", text) else "astronaut"}
        if cast["them"]["species"] == "astronaut":
            cast["them"]["hair"] = "ShortMessy"
    whole = " ".join([title] + sentences).lower()
    past = not space and len(re.findall(PAST_STORY, whole)) >= 2
    you = _to_viewer(whole)
    if you:
        me_re = r"\b(you|your|du|dich|dir|dein\w*)\b"
    if past and len(re.findall(VIKINGS, whole)) >= 2:
        cast["them"].update(species="viking", facialHair="Full")
    scenes, setting = [], "bridge" if space else "village" if past else "home"
    for i, s in enumerate([title] + sentences):
        low = s.lower()
        face, anim, word, sfx, part = None, "idle", "", "none", "none"
        for pat, val in moods:
            if re.search(pat, low):
                face, anim, word, sfx, part = val
                break
        if face is None:
            face, anim, word, sfx = idle_beats[i % len(idle_beats)] if i % 2 else ("Smile", "idle", "", "none")
        for pat, st in SPACE_SETS if space else PAST_SETS if past else set_words:
            if re.search(pat, low):
                setting = st
                break
        item = next((v for k, v in item_words.items() if re.search(r"\b" + re.escape(k), low)), "none")
        if space:
            item = next((v for pat, v in SPACE_ITEMS if re.search(pat, low)), item)
            sfx = "alarm" if part == "sweat" else SPACE_SFX.get(item, sfx) if sfx in ("none", "pop") else sfx
        them = bool(re.search(they_re, low))
        me = bool(re.search(me_re, low))
        if not known:      # ohne Stichwörter: Figuren und Orte abwechseln
            them, me = i % 3 > 0, i % 3 < 2
            setting = ("home", "outside", "office", "kitchen")[i // 4 % 4]
        who = "them" if them and not me else "me"
        quote = re.search(r'["“„«»「]([^"“”«»「」]{2,60})["“”«»」]', s)
        bubble = ""
        if quote:
            q = quote.group(1).strip()
            bubble = _short(q, 26)
        two = them and me
        if two:
            actors = [{"id": "me", "x": -0.8, "size": "full", "body": rnd.choice(BODY_FULL[:5]),
                       "face": "Calm", "face2": face if who == "me" else "Awe", "anim": "idle",
                       "anim2": anim if who == "me" else "none", "talk": not you, "flip": False, "enter": "none"},
                      {"id": "them", "x": 0.8, "size": "full", "body": rnd.choice(BODY_FULL[:5]),
                       "face": "Suspicious", "face2": face, "anim": "idle", "anim2": anim, "talk": False,
                       "flip": True, "enter": "right" if i % 3 == 0 else "none"}]
            who = "them"
        elif item != "none":
            actors = [{"id": who, "x": -0.7, "size": "full", "body": rnd.choice(BODY_FULL[:5]), "face": "Calm",
                       "face2": face, "anim": "idle", "anim2": anim, "talk": who == "me" and not you, "flip": False,
                       "enter": "left" if i % 4 == 1 else "none"}]
        else:
            actors = [{"id": who, "x": 0, "size": "close", "body": rnd.choice(BODY_CLOSE[:8]), "face": "Calm",
                       "face2": face, "anim": "idle", "anim2": anim, "talk": who == "me" and not you, "flip": False,
                       "enter": "none"}]
        scenes.append({"first_sentence": i, "last_sentence": i, "bg": BGS[8] if space and i % 2 == 0 else BGS[i % 8], "burst": bool(word) and i % 2 == 1,
                       "setting": setting if space else "none" if (i == 0 or actors[0]["size"] == "close" and i % 2) else setting,
                       "setting_label": "HR" if " hr" in f" {low}" else "",
                       "actors": actors, "word": word, "item": item, "item_label": "", "item_x": 0.55,
                       "bubble_actor": who if bubble else "", "bubble": bubble, "particles": part,
                       "particles_actor": who, "punch": bool(word), "beat": 0.55, "beat_sfx": sfx})
    return normalize({"cast": cast, "hot_words": [], "scenes": scenes}, len(sentences) + 1)
