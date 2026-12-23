"""Story -> Szenenplan für die 3D-Animation.

Claude liest die Story und liefert:
  - eine feste Besetzung (jede Figur mit gleichbleibender Optik -> Figuren sehen in jeder Szene gleich aus)
  - pro Szene: welche Sätze sie abdeckt, einen Bild-Prompt im 3D-Animationsfilm-Stil und eine Kamerabewegung
Benötigt ANTHROPIC_API_KEY (oder `ant auth login`).
"""
import json

# Eigener Look "Diorama": die Story spielt als handgebaute Miniatur-Welt mit schlichten Figuren.
# Schlichte Figuren (runde Köpfe, Punktaugen) bleiben über Szenen hinweg viel konsistenter als Gesichter.
STYLE = ("tabletop miniature diorama, handcrafted 3D scene, tiny smooth matte figurines with simple round heads "
         "and dot eyes, tilt-shift macro photography, volumetric haze, deep shadows, vertical composition, "
         "no text, no watermark")

SCHEMA = {
    "type": "object",
    "properties": {
        "cast": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "look": {"type": "string"}},
            "required": ["name", "look"], "additionalProperties": False}},
        "setting_style": {"type": "string"},
        "scenes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "first_sentence": {"type": "integer"},
                "last_sentence": {"type": "integer"},
                "image_prompt": {"type": "string"},
                "motion_prompt": {"type": "string"},
                "camera": {"type": "string", "enum": ["push_in", "pull_out", "pan_left", "pan_right", "rise", "static"]},
            },
            "required": ["first_sentence", "last_sentence", "image_prompt", "motion_prompt", "camera"],
            "additionalProperties": False}},
    },
    "required": ["cast", "setting_style", "scenes"],
    "additionalProperties": False,
}

SYSTEM = """You storyboard short vertical videos that retell Reddit stories as a handcrafted miniature diorama world with small figurines.
Rules:
- Define every recurring character once in "cast" as a figurine with a concrete, unchanging look (build, clothing color, species). Describe them as figurines.
  Repeat that exact look text inside every image_prompt where the character appears, so they stay consistent.
- One scene per 1 to 3 sentences, about one scene every 4 to 7 seconds of narration. Scenes cover all
  sentences in order, without gaps or overlaps. Sentence indices are 0-based; index 0 is the title.
- image_prompt: one concrete, visual moment (who, doing what, where, emotion, lighting). No text, signs or
  captions in the image. Keep it safe for Instagram: no gore, no nudity, no real people or brands.
- motion_prompt: a short description of the motion for an image-to-video model (subtle character action + camera).
- Vary shot sizes (wide, medium, close-up) and cameras to keep it dynamic. The first scene must be a strong hook."""


def plan_scenes(title, sentences, niche_hint="", model="claude-opus-5-5"):
    import anthropic

    client = anthropic.Anthropic()
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate([title] + sentences))
    resp = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Niche: {niche_hint}\n\nStory sentences:\n{numbered}"}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("Szenenplanung abgelehnt")
    text = next(b.text for b in resp.content if b.type == "text")
    return normalize(json.loads(text), len(sentences) + 1)


def normalize(plan, n_sentences):
    """Erzwingt lückenlose, geordnete Szenen über alle Sätze."""
    scenes = sorted(plan["scenes"], key=lambda s: s["first_sentence"])
    out, nxt = [], 0
    for s in scenes:
        last = min(max(s["last_sentence"], nxt), n_sentences - 1)
        if nxt > n_sentences - 1:
            break
        out.append({**s, "first_sentence": nxt, "last_sentence": last})
        nxt = last + 1
    if out and nxt <= n_sentences - 1:
        out[-1]["last_sentence"] = n_sentences - 1
    plan["scenes"] = out
    return plan


def full_prompt(scene, plan, light=""):
    return f"{scene['image_prompt']}, {plan.get('setting_style', '')}, {STYLE}, {light}".strip(", ")
