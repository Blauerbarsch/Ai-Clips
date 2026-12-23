"""Das Sprachmodell plant die Low-Poly-Szenen aus einem festen Baukasten (Sets, Bewegungen, Kameras).
Weil nur bekannte Bausteine erlaubt sind, ist jede Szene renderbar und sieht immer gleich gut/dumm aus."""
import re

from . import planner

SETS = ["council", "corridor", "space", "hangar", "garage", "room", "office", "street", "street_night",
        "airplane", "store"]
ACTIONS = ["idle", "talk", "walk", "run", "laugh", "shrug", "point", "wave", "cheer", "jump", "shock", "angry",
           "sad", "type", "stare", "sneak"]
CAMERAS = ["default", "close", "push_in", "pull_out", "orbit", "low", "high"]

ACTOR = {"type": "object", "properties": {
    "id": {"type": "string"}, "x": {"type": "number"}, "z": {"type": "number"},
    "from": {"type": "number"}, "face": {"type": "number"},
    "action": {"type": "string", "enum": ACTIONS}, "talk": {"type": "boolean"}},
    "required": ["id", "x", "action", "talk"], "additionalProperties": False}
SHIP = {"type": "object", "properties": {
    "id": {"type": "string"}, "style": {"type": "string", "enum": ["rusty", "sleek"]},
    "x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"},
    "action": {"type": "string", "enum": ["fly", "dark"]}},
    "required": ["id", "style", "x", "y", "z", "action"], "additionalProperties": False}
HEAD = {"type": "object", "properties": {
    "cast": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "kind": {"type": "string", "enum": ["human", "alien"]},
        "color": {"type": "string"}, "hat": {"type": "string", "enum": ["none", "hair", "longhair", "cap", "helmet"]},
        "accent": {"type": "string"}, "skin": {"type": "string"}},
        "required": ["id", "kind", "color", "hat", "accent", "skin"], "additionalProperties": False}}},
    "required": ["cast"], "additionalProperties": False}
SCENE = {"type": "object", "properties": {
        "first_sentence": {"type": "integer"}, "last_sentence": {"type": "integer"},
        "set": {"type": "string", "enum": SETS}, "camera": {"type": "string", "enum": CAMERAS},
        "focus": {"type": "string"},
        "crowd": {"type": "string", "enum": ["idle", "laugh", "cheer", "vote"]},
        "meteors": {"type": "boolean"},
        "actors": {"type": "array", "items": ACTOR}, "ships": {"type": "array", "items": SHIP}},
        "required": ["first_sentence", "last_sentence", "set", "camera", "actors"], "additionalProperties": False}

SYSTEM = f"""You direct short, simple, funny low-poly 3D cartoons that retell Reddit stories.
You can only use these building blocks:
- sets: {", ".join(SETS)} (council = round alien parliament with an audience crowd)
- actions for characters: {", ".join(ACTIONS)}
- cameras: {", ".join(CAMERAS)}; "focus" = character id the camera looks at
- space set: ships (rusty or sleek) and optional meteors
Rules:
- Define each character once in "cast" (kind human/alien, hex colors for clothing "color", "accent" for hair/hat, "skin").
  Use different colors so viewers can tell characters apart.
- One scene per 1 to 3 sentences (about every 4 to 7 seconds), covering all sentences in order. Index 0 is the title.
- 1 to 3 characters per scene. x is between -2 and 2 (left/right), z between -2 and 0. "from" = x where a walking
  character starts. "face" = turn in radians (positive = turn right). talk=true for the character whose line is spoken.
- Pick actions that exaggerate the emotion of the sentence. Keep it simple and readable on a phone."""


def plan(title, sentences, prof, log=print, tick=None):
    return planner.plan(title, sentences, prof, SYSTEM, HEAD, SCENE, _fix_scene, fallback(title, sentences), log, tick)


def _fix_scene(sc, cast):
    actors = []
    for a in sc.get("actors", [])[:3]:
        if a.get("id") in cast:
            a = {k: v for k, v in a.items() if k in ACTOR["properties"] and v is not None}
            a["action"] = a.get("action") if a.get("action") in ACTIONS else "idle"
            a["x"] = min(2, max(-2, float(a.get("x") or 0)))
            actors.append({"talk": False, **a})
    out = {k: v for k, v in sc.items() if k in SCENE["properties"] and v is not None}
    out.update(actors=actors, set=sc.get("set") if sc.get("set") in SETS else "room",
               camera=sc.get("camera") if sc.get("camera") in CAMERAS else "default")
    if not actors and out["set"] not in ("space", "council"):
        out["actors"] = [{"id": next(iter(cast)), "x": 0, "action": "talk", "talk": True}]
    return out


# --- Ersatzplaner ohne Sprachmodell ---
_SETS = [(r"\b(space|ship|planet|alien|galax|weltraum|schiff|planet)", "corridor"),
         (r"\b(office|work|boss|manager|desk|büro|arbeit|chef)", "office"),
         (r"\b(store|shop|customer|laden|kunde|markt)", "store"), (r"\b(car|garage|truck|auto|werkstatt)", "garage"),
         (r"\b(plane|flight|flug)", "airplane"), (r"\b(night|dark|nacht|dunkel)", "street_night"),
         (r"\b(street|outside|straße|draußen)", "street"), (r"\b(home|house|room|kitchen|haus|zimmer|küche)", "room")]
_ACTIONS = [(r"\b(laugh|joke|lach|witz)", "laugh"), (r"\b(angry|furious|yell|scream|wütend|schrie|brüll)", "angry"),
            (r"\b(cry|cried|sad|wein|traurig)", "sad"), (r"\b(won|finally|happy|great|endlich|glücklich|gewonnen)", "cheer"),
            (r"\b(sudden|shock|realiz|scared|plötzlich|schock|angst)", "shock"), (r"\b(ran|run|rannte|lief)", "run"),
            (r"\b(walk|went|ging)", "walk"), (r"\b(know|maybe|weiß|vielleicht)", "shrug")]


def fallback(title, sentences):
    cast = {"me": {"kind": "human", "color": "#ff8a3d", "hat": "hair", "accent": "#5a3a22", "skin": "#f1c9a5"},
            "them": {"kind": "human", "color": "#4d8dff", "hat": "cap", "accent": "#d33a3a", "skin": "#c98d63"}}
    scenes, place = [], "room"
    for i, s in enumerate([title] + sentences):
        low = s.lower()
        place = next((v for p, v in _SETS if re.search(p, low)), place)
        act = next((v for p, v in _ACTIONS if re.search(p, low)), ("talk", "point", "stare", "wave")[i % 4])
        them = bool(re.search(r"\b(he|she|they|his|her|him|them|er|sie|ihm|ihr|ihn)\b", low))
        actors = [{"id": "me", "x": -0.8 if them else 0, "action": "talk" if them else act, "talk": True}]
        if them:
            actors.append({"id": "them", "x": 0.8, "action": act, "talk": False})
        scenes.append({"first_sentence": i, "last_sentence": i, "set": place, "camera": ("default", "close")[i % 2],
                       "actors": actors})
    return {"cast": cast, "scenes": scenes}
