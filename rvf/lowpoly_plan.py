"""Claude plant die Low-Poly-Szenen aus einem festen Baukasten (Sets, Bewegungen, Kameras).
Weil nur bekannte Bausteine erlaubt sind, ist jede Szene renderbar und sieht immer gleich gut/dumm aus."""
import json

from .scenes import normalize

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
SCHEMA = {"type": "object", "properties": {
    "cast": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "kind": {"type": "string", "enum": ["human", "alien"]},
        "color": {"type": "string"}, "hat": {"type": "string", "enum": ["none", "hair", "longhair", "cap", "helmet"]},
        "accent": {"type": "string"}, "skin": {"type": "string"}},
        "required": ["id", "kind", "color", "hat", "accent", "skin"], "additionalProperties": False}},
    "scenes": {"type": "array", "items": {"type": "object", "properties": {
        "first_sentence": {"type": "integer"}, "last_sentence": {"type": "integer"},
        "set": {"type": "string", "enum": SETS}, "camera": {"type": "string", "enum": CAMERAS},
        "focus": {"type": "string"},
        "crowd": {"type": "string", "enum": ["idle", "laugh", "cheer", "vote"]},
        "meteors": {"type": "boolean"},
        "actors": {"type": "array", "items": ACTOR}, "ships": {"type": "array", "items": SHIP}},
        "required": ["first_sentence", "last_sentence", "set", "camera", "actors"], "additionalProperties": False}}},
    "required": ["cast", "scenes"], "additionalProperties": False}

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


def plan(title, sentences, prof, model="claude-opus-5-5"):
    import anthropic

    client = anthropic.Anthropic()
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate([title] + sentences))
    resp = client.beta.messages.create(
        model=model, max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Channel: {prof.get('display_name', '')}\n\nStory sentences:\n{numbered}"}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("Szenenplanung abgelehnt")
    data = json.loads(next(b.text for b in resp.content if b.type == "text"))
    data["cast"] = {c.pop("id"): {k: v for k, v in c.items() if v != "none"} for c in data["cast"]}
    return normalize(data, len(sentences) + 1)
