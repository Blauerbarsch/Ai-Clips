"""Claude plant 2D-Comic-Szenen (Remotion, cartoon/) aus einem festen Baukasten.
Nur bekannte Bausteine sind erlaubt, daher ist jede Szene renderbar.
Ohne ANTHROPIC_API_KEY gibt es einen einfachen Ersatzplaner (Stichwörter -> Mimik)."""
import json
import os
import random
import re

from .scenes import normalize

HAIR = ["Afro", "Bald", "BaldSides", "Bangs", "Bun", "BunCurly", "Buns", "CornRows", "FlatTop", "GrayBun", "GrayMedium",
        "GrayShort", "HatHip", "Hijab", "Long", "LongAfro", "LongBangs", "LongCurly", "Medium", "MediumBangs",
        "MediumLong", "MediumShort", "MediumStraight", "Mohawk", "Pomp", "ShavedSides", "Short", "ShortCurly",
        "ShortMessy", "ShortVolumed", "ShortWavy", "Twists", "Beanie", "Turban"]
ACCESSORY = ["None", "GlassRoundThick", "GlassButterfly", "GlassAviator", "SunglassWayfarer", "Eyepatch"]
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
SETTINGS = ["none", "kitchen", "office", "meeting", "door", "home", "outside", "party"]
ITEMS = ["none", "lunchbox", "chili", "food", "phone", "money", "heart", "broken_heart", "letter", "laptop", "cake",
         "ring", "trophy", "car", "skull", "gift", "coffee", "bomb", "key"]
PARTICLES = ["none", "tears", "confetti", "steam", "sweat", "crumbs"]
SFX = ["none", "boom", "slap", "boing", "scratch", "wahwah", "tada", "ding", "sizzle"]

ACTOR = {"type": "object", "properties": {
    "id": {"type": "string"}, "x": {"type": "number"},
    "size": {"type": "string", "enum": ["full", "close"]},
    "body": {"type": "string", "enum": BODY_FULL + BODY_CLOSE},
    "face": {"type": "string", "enum": FACES}, "face2": {"type": "string", "enum": ["none"] + FACES},
    "anim": {"type": "string", "enum": ANIMS}, "anim2": {"type": "string", "enum": ["none"] + ANIMS},
    "talk": {"type": "boolean"}, "flip": {"type": "boolean"},
    "enter": {"type": "string", "enum": ["none", "left", "right"]}},
    "required": ["id", "x", "size", "body", "face", "face2", "anim", "anim2", "talk", "flip", "enter"],
    "additionalProperties": False}
SCHEMA = {"type": "object", "properties": {
    "cast": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "hair": {"type": "string", "enum": HAIR},
        "color": {"type": "string", "enum": COLORS}, "accessory": {"type": "string", "enum": ACCESSORY},
        "facialHair": {"type": "string", "enum": FACIAL}},
        "required": ["id", "hair", "color", "accessory", "facialHair"], "additionalProperties": False}},
    "hot_words": {"type": "array", "items": {"type": "string"}},
    "scenes": {"type": "array", "items": {"type": "object", "properties": {
        "first_sentence": {"type": "integer"}, "last_sentence": {"type": "integer"},
        "bg": {"type": "string", "enum": BGS}, "burst": {"type": "boolean"},
        "setting": {"type": "string", "enum": SETTINGS}, "setting_label": {"type": "string"},
        "actors": {"type": "array", "items": ACTOR},
        "word": {"type": "string"}, "item": {"type": "string", "enum": ITEMS}, "item_label": {"type": "string"},
        "item_x": {"type": "number"}, "bubble_actor": {"type": "string"}, "bubble": {"type": "string"},
        "particles": {"type": "string", "enum": PARTICLES}, "particles_actor": {"type": "string"},
        "punch": {"type": "boolean"}, "beat": {"type": "number"}, "beat_sfx": {"type": "string", "enum": SFX}},
        "required": ["first_sentence", "last_sentence", "bg", "burst", "setting", "setting_label", "actors", "word",
                     "item", "item_label", "item_x", "bubble_actor", "bubble", "particles", "particles_actor",
                     "punch", "beat", "beat_sfx"], "additionalProperties": False}}},
    "required": ["cast", "hot_words", "scenes"], "additionalProperties": False}

SYSTEM = f"""You direct fast, funny 2D comic-sticker cartoons that retell Reddit stories for Instagram Reels.
Characters are hand-drawn "Open Peeps" with one signature colour each. Keep it punchy: every scene must have something
happening (an expression change, a comic word, an item popping in, particles, a speech bubble).
Building blocks (use ONLY these):
- cast: hair, colour (hex from the list, a different colour per character), accessory, facialHair
- body: full-body poses {", ".join(BODY_FULL)} (size "full") or upper-body poses {", ".join(BODY_CLOSE)} (size "close")
- faces: {", ".join(FACES)}. face = at scene start, face2 = after the beat ("none" = keep)
- anims: idle, walk, sneak, laugh, shake (panic/rage), sob (crying), jump (joy). anim2 = after the beat
- enter: walk in from left/right, or none. flip = mirror (to face the other character)
- backgrounds bg: {", ".join(BGS)}; burst = spinning comic rays (use for energetic moments, not every scene)
- setting (background props): {", ".join(SETTINGS)}; setting_label = text on the door sign (max 4 letters, e.g. HR, BOSS)
- item (big prop in the middle): {", ".join(ITEMS)}; item_label = short sticker text on it (max 18 chars) or ""
- particles: {", ".join(PARTICLES)} (particles_actor = whose head)
- word: comic sound word shown at the beat (max 9 letters, e.g. YOINK!, SLAP!, NOPE!, WAAAH!, BOOM!) or ""
- bubble: what a character says/thinks (max 26 chars, bubble_actor = id) or ""
- beat: 0..1 position of the gag moment in the scene; beat_sfx: {", ".join(SFX)}; punch = short zoom at the beat
Rules:
- Scenes cover all sentences in order, index 0 is the title. Make ONE scene per sentence (two short sentences may share
  one). Scenes are only 2 to 4 seconds long, so cuts are fast.
- 1 to 3 characters per scene; x from -1 (left) to 1 (right). A single "close" character fits x=0. Put the item where no
  character stands (item_x). Never cover faces with items.
- Consecutive scenes should change bg colour. Exaggerate emotions. Keep text very short and readable on a phone.
- hot_words: 5 to 12 important words of the story that should be highlighted in the subtitles."""


def plan(title, sentences, prof, model="claude-opus-5-5"):
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return fallback(title, sentences)
    try:
        return _plan_ai(title, sentences, prof, model)
    except Exception as e:  # kein Netz, kein Guthaben o. ä.: trotzdem ein Video liefern
        print(f"    KI-Szenenplan nicht möglich ({e}), nutze einfachen Plan")
        return fallback(title, sentences)


def _plan_ai(title, sentences, prof, model):
    import anthropic

    client = anthropic.Anthropic()
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate([title] + sentences))
    resp = client.beta.messages.create(
        model=model, max_tokens=32000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Channel: {prof.get('display_name', '')}\n\nStory sentences:\n{numbered}"}],
    )
    if resp.stop_reason == "refusal":
        return fallback(title, sentences)
    data = json.loads(next(b.text for b in resp.content if b.type == "text"))
    return finish(data, len(sentences) + 1)


def finish(data, n):
    cast = {}
    for c in data["cast"]:
        cid = c.pop("id")
        cast[cid] = {k: v for k, v in c.items() if v != "None"}
    data["cast"] = cast
    return normalize(data, n)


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
              "food": "food", "curry": "food", "car": "car", "cake": "cake", "ring": "ring", "letter": "letter",
              "email": "laptop", "laptop": "laptop", "computer": "laptop", "coffee": "coffee", "gift": "gift",
              "key": "key", "love": "heart", "breakup": "broken_heart", "dumped": "broken_heart"}


SET_WORDS = [(r"\b(office|work|boss|manager|hr|coworker|desk|meeting)", "office"),
             (r"\b(kitchen|fridge|lunch|dinner|cook|food)", "kitchen"),
             (r"\b(party|wedding|birthday|celebrat)", "party"),
             (r"\b(street|car|truck|park|parking|outside|driveway|tow)", "outside"),
             (r"\b(home|house|apartment|room|landlord|neighbor|door)", "home")]
IDLE_BEATS = [("Awe", "idle", "WHAT?!", "scratch"), ("Suspicious", "idle", "HMM...", "none"),
              ("Cheeky", "idle", "", "pop"), ("Concerned", "idle", "UH OH", "boing")]


def fallback(title, sentences):
    """Ohne KI: Stimmung, Gegenstand, Ort und Sprechblasen per Stichwort. Schlichter als der KI-Plan."""
    rnd = random.Random(len(title) * 31 + len(sentences))
    cast = {"me": {"hair": rnd.choice(["Long", "Bun", "MediumShort", "ShortMessy"]), "color": "#ffd54f"},
            "them": {"hair": rnd.choice(["ShortMessy", "Afro", "BaldSides", "LongCurly"]), "color": "#69f0ae"}}
    if rnd.random() < 0.5:
        cast["them"]["facialHair"] = "Goatee"
    scenes, setting = [], "home"
    for i, s in enumerate([title] + sentences):
        low = s.lower()
        face, anim, word, sfx, part = None, "idle", "", "none", "none"
        for pat, val in MOODS:
            if re.search(pat, low):
                face, anim, word, sfx, part = val
                break
        if face is None:
            face, anim, word, sfx = IDLE_BEATS[i % len(IDLE_BEATS)] if i % 2 else ("Smile", "idle", "", "none")
        for pat, st in SET_WORDS:
            if re.search(pat, low):
                setting = st
                break
        item = next((v for k, v in ITEM_WORDS.items() if re.search(r"\b" + re.escape(k), low)), "none")
        them = bool(re.search(r"\b(he|she|they|his|her|him|them)\b", low))
        me = bool(re.search(r"\b(i|me|my|we)\b", low))
        who = "them" if them and not me else "me"
        quote = re.search(r'["“]([^"”]{2,60})["”]', s)
        bubble = ""
        if quote:
            q = quote.group(1).strip()
            bubble = q if len(q) <= 26 else q[:24].rsplit(" ", 1)[0] + "…"
        two = them and me
        if two:
            actors = [{"id": "me", "x": -0.8, "size": "full", "body": rnd.choice(BODY_FULL[:5]),
                       "face": "Calm", "face2": face if who == "me" else "Awe", "anim": "idle",
                       "anim2": anim if who == "me" else "none", "talk": True, "flip": False, "enter": "none"},
                      {"id": "them", "x": 0.8, "size": "full", "body": rnd.choice(BODY_FULL[:5]),
                       "face": "Suspicious", "face2": face, "anim": "idle", "anim2": anim, "talk": False,
                       "flip": True, "enter": "right" if i % 3 == 0 else "none"}]
            who = "them"
        elif item != "none":
            actors = [{"id": who, "x": -0.7, "size": "full", "body": rnd.choice(BODY_FULL[:5]), "face": "Calm",
                       "face2": face, "anim": "idle", "anim2": anim, "talk": who == "me", "flip": False,
                       "enter": "left" if i % 4 == 1 else "none"}]
        else:
            actors = [{"id": who, "x": 0, "size": "close", "body": rnd.choice(BODY_CLOSE[:8]), "face": "Calm",
                       "face2": face, "anim": "idle", "anim2": anim, "talk": who == "me", "flip": False,
                       "enter": "none"}]
        scenes.append({"first_sentence": i, "last_sentence": i, "bg": BGS[i % 8], "burst": bool(word) and i % 2 == 1,
                       "setting": "none" if (i == 0 or actors[0]["size"] == "close" and i % 2) else setting,
                       "setting_label": "HR" if " hr" in f" {low}" else "",
                       "actors": actors, "word": word, "item": item, "item_label": "", "item_x": 0.55,
                       "bubble_actor": who if bubble else "", "bubble": bubble, "particles": part,
                       "particles_actor": who, "punch": bool(word), "beat": 0.55, "beat_sfx": sfx})
    return normalize({"cast": cast, "hot_words": [], "scenes": scenes}, len(sentences) + 1)
