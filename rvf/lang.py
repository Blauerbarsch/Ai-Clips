"""Sprachen (Deutsch/Englisch) und Stimmen-Katalog. Alles, was von der Sprache abhängt, steht hier:
welche Stimme liest vor, welche Texte setzt das Programm selbst ein, welche Sprache hat ein Text."""
import re

LANGS = {"de": "Deutsch", "en": "English"}
DEFAULT = "en"

# Texte, die das Programm selbst spricht oder einblendet.
# "follow" muss genau 4 Wörter haben und mit der Zahl enden (write_overlay blendet diese Wörter aus).
TEXTS = {
    "en": {"part": "Part {n}. {title}", "follow": "Follow for part {n}!", "follow_banner": "FOLLOW FOR PART {n}",
           "more_banner": "FOLLOW FOR MORE", "part_label": "PART {n}/{of}", "caption_part": "(Part {n}/{of})",
           "caption_follow": "Follow {handle} for Part {n}!", "caption_author": "Story by u/{author}",
           "caption_sub": " on r/{sub}", "fiction": "Fictional story.", "ai_voice": "AI-generated voice.",
           "sample": "Hi! This is how I sound when I tell your story. Ready when you are."},
    "de": {"part": "Teil {n}. {title}", "follow": "Folgt für Teil {n}!", "follow_banner": "FOLGT FÜR TEIL {n}",
           "more_banner": "FOLGT FÜR MEHR", "part_label": "TEIL {n}/{of}", "caption_part": "(Teil {n}/{of})",
           "caption_follow": "Folgt {handle} für Teil {n}!", "caption_author": "Story von u/{author}",
           "caption_sub": " auf r/{sub}", "fiction": "Frei erfundene Geschichte.", "ai_voice": "Stimme mit KI erzeugt.",
           "sample": "Hallo! So klinge ich, wenn ich deine Geschichte erzähle. Von mir aus kann es losgehen."},
}


def t(lang, key, **kw):
    return TEXTS.get(lang, TEXTS[DEFAULT])[key].format(**kw)


# ---------------------------------------------------------------- Stimmen
# Nur Stimmen, deren Lizenz veröffentlichte Videos erlaubt. Bewusst nicht dabei: Piper „thorsten-high“
# (auf einer Stimme aufgebaut, deren Daten nur für Forschung frei sind), „pavoque“ (nicht kommerziell).
def _kokoro(vid, name, gender):
    return vid, {"name": name, "gender": gender, "langs": ["en"], "license": "Kokoro, Apache 2.0",
                 "note": "britisch" if vid[0] == "b" else "amerikanisch",
                 "spec": {"engine": "kokoro", "voice": vid, "lang": "en-gb" if vid[0] == "b" else "en-us"}}


def _piper(vid, name, gender, model, note, lic, speaker=None):
    return vid, {"name": name, "gender": gender, "langs": ["de"], "license": lic, "note": note,
                 "spec": {"engine": "piper", "voice": vid, "model": model, "speaker": speaker}}


def _super(style, gender, note):
    return "st_" + style, {"name": f"{'Frau' if gender == 'f' else 'Mann'} {style[1]}", "gender": gender, "langs": ["de", "en"], "ai_label": True,
                           "license": "Supertonic 3, OpenRAIL-M (Video als KI-Stimme kennzeichnen)", "note": note,
                           "spec": {"engine": "supertonic", "voice": "st_" + style, "style": style}}


VOICES = dict([
    _super("F1", "f", "mittel"), _super("F2", "f", "hell"), _super("F3", "f", "ruhig"),
    _super("F4", "f", "schnell"), _super("F5", "f", "tief"),
    _super("M1", "m", "hell"), _super("M2", "m", "tief"), _super("M3", "m", "schnell"),
    _super("M4", "m", "mittel"), _super("M5", "m", "sehr tief"),
    _piper("de_thorsten", "Thorsten", "m", "de_DE-thorsten-medium", "neutral", "Thorsten-Voice, CC0"),
    _piper("de_thorsten_amused", "Thorsten", "m", "de_DE-thorsten_emotional-medium", "amüsiert",
           "Thorsten-Voice, CC0", 0),
    _piper("de_thorsten_angry", "Thorsten", "m", "de_DE-thorsten_emotional-medium", "wütend",
           "Thorsten-Voice, CC0", 1),
    _piper("de_thorsten_whisper", "Thorsten", "m", "de_DE-thorsten_emotional-medium", "flüsternd",
           "Thorsten-Voice, CC0", 7),
    _piper("de_kerstin", "Kerstin", "f", "de_DE-kerstin-medium", "neutral",
           "Kerstin, CC0 (Basis: Hi-Fi TTS, CC BY 4.0)"),
    _kokoro("am_michael", "Michael", "m"), _kokoro("am_adam", "Adam", "m"), _kokoro("am_puck", "Puck", "m"),
    _kokoro("am_onyx", "Onyx", "m"), _kokoro("am_fenrir", "Fenrir", "m"), _kokoro("af_heart", "Heart", "f"),
    _kokoro("af_bella", "Bella", "f"), _kokoro("af_nicole", "Nicole", "f"), _kokoro("af_sarah", "Sarah", "f"),
    _kokoro("af_sky", "Sky", "f"), _kokoro("bm_lewis", "Lewis", "m"), _kokoro("bm_george", "George", "m"),
    _kokoro("bf_emma", "Emma", "f"), _kokoro("bf_isabella", "Isabella", "f"),
])
FALLBACK_VOICE = {"de": {"voice": "de_thorsten", "speed": 1.1}, "en": {"voice": "am_michael", "speed": 1.12}}


def voices_for(lang):
    return [v for v, x in VOICES.items() if lang in x["langs"]]


def expand(voice, lang):
    """{voice: st_F1, speed: 1.2} -> vollständige Angaben für rvf/tts.py. Unbekannte Stimmen bleiben, wie sie sind."""
    voice = dict(voice)
    if voice.get("voice") in VOICES:
        voice = {**voice, **VOICES[voice["voice"]]["spec"]}
    if voice.get("engine") == "supertonic":
        voice["lang"] = lang
    return voice


def profile_voice(prof, lang):
    """Stimme des Profils für diese Sprache: `voice` gilt für die Profilsprache (Standard en), sonst `<sprache>: {voice: …}`."""
    own = prof.get("language", DEFAULT) == lang
    voice = prof.get("voice") if own else (prof.get(lang) or {}).get("voice")
    return expand(voice or FALLBACK_VOICE[lang], lang)


def resolve_voice(prof, lang, voice_id=None, speed=None, log=None):
    voice = profile_voice(prof, lang)
    if voice_id and voice_id != voice.get("voice"):
        info = VOICES.get(voice_id)
        if info and lang not in info["langs"]:
            if log:
                log(f"    Stimme {voice_id} spricht kein {LANGS[lang]}, nehme {voice['voice']}")
        elif info:
            voice = expand({"voice": voice_id, "speed": voice.get("speed", 1.0)}, lang)
        else:
            voice["voice"] = voice_id
    if speed:
        voice["speed"] = float(speed)
    return voice


def hashtags(prof, lang):
    own = prof.get("language", DEFAULT) == lang
    return (prof.get("hashtags") if own else (prof.get(lang) or {}).get("hashtags")) or prof.get("hashtags", "")


# ---------------------------------------------------------------- Sprache erkennen
WORDS = {
    "de": set("der die das und ich nicht ist ein eine einen mein meine mir mich dem den zu mit auf war hat habe sie er wir "
              "als auch dass sich für von bei aber dann noch nur wie weil wenn im am".split()),
    "en": set("the and i not is a an my me to with on was has have she he we as also that for of at but then "
              "still only how because when in it you they his her".split()),
}


def detect(text):
    """Einfache Erkennung über häufige kleine Wörter. Im Zweifel Englisch."""
    toks = re.findall(r"[^\W\d_]+", text.lower())
    n = {k: sum(w in ws for w in toks) for k, ws in WORDS.items()}
    if re.search(r"[äöüß]", text.lower()):
        n["de"] += 2
    return "de" if n["de"] > n["en"] else "en"


def pick(lang, text):
    """Gewählte Sprache, oder bei "auto"/leer/unbekannt die Sprache des Textes."""
    return lang if lang in LANGS else detect(text)
