"""Schreibt aus deinem eigenen Prompt eine fertige Story (Titel + Text) in passender Länge."""
import json

WORDS_PER_SECOND = 2.7   # Kokoro bei Tempo ~1.15

SCHEMA = {"type": "object", "properties": {"title": {"type": "string"}, "body": {"type": "string"}},
          "required": ["title", "body"], "additionalProperties": False}


def write_story(prompt, seconds_total, parts=1, language="English", channel="", model="claude-opus-5-5"):
    import anthropic

    words = int(seconds_total * WORDS_PER_SECOND)
    client = anthropic.Anthropic()
    part_hint = (f"It will be cut into {parts} parts, so build a cliffhanger near every 1/{parts} of the text."
                 if parts and parts > 1 else "")
    system = ("You write gripping first-person stories in the style of popular Reddit story posts, "
              "to be read aloud by a narrator in a short video. Plain spoken language, short sentences, "
              "concrete details, dialogue in quotes, a strong hook in the first sentence and a satisfying ending. "
              "No markdown, no hashtags, no emojis. The title is a Reddit-style post title.")
    resp = client.beta.messages.create(
        model=model, max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=system,
        messages=[{"role": "user", "content":
                   f"Channel: {channel}\nLanguage: {language}\nLength: about {words} words.\n{part_hint}\n\n"
                   f"Story idea from the creator:\n{prompt}"}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("Die KI hat diesen Prompt abgelehnt")
    data = json.loads(next(b.text for b in resp.content if b.type == "text"))
    return data["title"].strip(), data["body"].strip()


def parse_own_text(text):
    """Eigener Text: erste Zeile = Titel, Rest = Story."""
    lines = [l for l in text.strip().split("\n")]
    if len(lines) < 2:
        raise ValueError("Bitte erste Zeile = Titel, danach die Story")
    return lines[0].strip(), "\n".join(lines[1:]).strip()
