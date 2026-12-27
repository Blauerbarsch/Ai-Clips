"""Sprachen und Stimmen-Katalog. Alles, was von der Sprache abhängt, steht hier: welche Stimme liest vor,
welche Texte setzt das Programm selbst ein, welche Sprache hat ein Text. Die Texte der weiteren Sprachen: lang_data.py."""
import os
import re
from functools import lru_cache

from .lang_data import CHOICE, LANGUAGES as MORE

LANGS = {"de": "Deutsch", "en": "English", **{k: v[0] for k, v in sorted(MORE.items(), key=lambda x: x[1][0])}}
NATIVE = {"de": "Deutsch", "en": "English", **{k: v[1] for k, v in MORE.items()}}
LLM_NAMES = {"de": "German", "en": "English", **{k: v[2] for k, v in MORE.items()}}   # für das Sprachmodell
DEFAULT = "en"

# Texte, die das Programm selbst spricht oder einblendet.
TEXTS = {
    "en": {"part_name": "Part {n}", "part": "Part {n}. {title}", "follow": "Follow for part {n}!", "follow_banner": "FOLLOW FOR PART {n}",
           "more_banner": "FOLLOW FOR MORE", "part_label": "PART {n}/{of}", "caption_part": "(Part {n}/{of})",
           "caption_follow": "Follow {handle} for Part {n}!", "caption_author": "Story by u/{author}",
           "caption_sub": " on r/{sub}", "fiction": "Fictional story.", "ai_voice": "AI-generated voice.",
           "sample": "Hi! This is how I sound when I tell your story. Ready when you are."},
    "de": {"part_name": "Teil {n}", "part": "Teil {n}. {title}", "follow": "Folgt für Teil {n}!", "follow_banner": "FOLGT FÜR TEIL {n}",
           "more_banner": "FOLGT FÜR MEHR", "part_label": "TEIL {n}/{of}", "caption_part": "(Teil {n}/{of})",
           "caption_follow": "Folgt {handle} für Teil {n}!", "caption_author": "Story von u/{author}",
           "caption_sub": " auf r/{sub}", "fiction": "Frei erfundene Geschichte.", "ai_voice": "Stimme mit KI erzeugt.",
           "sample": "Hallo! So klinge ich, wenn ich deine Geschichte erzähle. Von mir aus kann es losgehen."},
}


def _texts(part, follow, more, fiction, ai_voice, sample):
    return {"part_name": part, "part": part + ". {title}", "follow": follow, "follow_banner": follow.strip("¡!！ ").upper().replace("{N}", "{n}"),
            "more_banner": more.upper(), "part_label": part.upper().replace("{N}", "{n}/{of}"),
            "caption_part": "(" + part.replace("{n}", "{n}/{of}") + ")", "caption_follow": follow + " {handle}",
            "caption_author": "u/{author}", "caption_sub": ", r/{sub}", "fiction": fiction, "ai_voice": ai_voice,
            "sample": sample}


TEXTS.update({k: _texts(*v[3:]) for k, v in MORE.items()})
# „i“ wird im Türkischen zu „İ“, griechische Großbuchstaben haben keinen Akzent, „2. rész“ behält nur einen Punkt.
TEXTS["tr"].update(follow_banner="TAKİP ET, SIRADA BÖLÜM {n} VAR", more_banner="DEVAMI İÇİN TAKİP ET")
TEXTS["el"].update(follow_banner="ΑΚΟΛΟΥΘΗΣΤΕ ΓΙΑ ΤΟ ΜΕΡΟΣ {n}", more_banner="ΑΚΟΛΟΥΘΗΣΤΕ ΓΙΑ ΠΕΡΙΣΣΟΤΕΡΑ",
                   part_label="ΜΕΡΟΣ {n}/{of}")
for _k in ("hu", "lv", "eu", "is"):
    TEXTS[_k]["part_label"] = TEXTS[_k]["part_label"].replace("{of}.", "{of}")
    TEXTS[_k]["caption_part"] = TEXTS[_k]["caption_part"].replace("{of}.", "{of}")


def t(lang, key, **kw):
    return TEXTS.get(lang, TEXTS[DEFAULT])[key].format(**kw)


def choice(lang):
    """Abstimmung am Ende: Frage und zwei Antworten."""
    return dict(zip("qab", CHOICE.get(lang, CHOICE[DEFAULT])))


# ---------------------------------------------------------------- Stimmen
# Nur Stimmen, deren Lizenz veröffentlichte Videos erlaubt. Bewusst nicht dabei:
# - Piper „thorsten-high“, „gwryw_gogleddol“, „huayan-medium“: auf der Stimme „lessac“ aufgebaut (nur für Forschung frei)
# - nicht kommerziell: „pavoque“, Thai, Hebräisch, Luxemburgisch, Kurdisch, Sorbisch, „xiao_ya“
# - Lizenz unklar: Urdu, Georgisch, Swahili, Armenisch, einzelne persische und isländische Stimmen
SUPER_LANGS = ("ar bg cs da de el en es et fi fr hi hr hu id it ja ko lt lv nl pl pt ro ru sk sl sv tr uk vi").split()


def _kokoro(vid, name, gender):
    return vid, {"name": name, "gender": gender, "langs": ["en"], "license": "Kokoro, Apache 2.0", "package": "kokoro",
                 "note": "britisch" if vid[0] == "b" else "amerikanisch",
                 "spec": {"engine": "kokoro", "voice": vid, "lang": "en-gb" if vid[0] == "b" else "en-us"}}


def _piper(vid, name, gender, model, note, lic, speaker=None, credit=""):
    """credit: Namensnennung für die Beschreibung (CC BY und CC BY-SA)."""
    lang = vid.split("_")[0]
    return vid, {"name": name, "gender": gender, "langs": [lang], "license": lic, "note": note, "package": model,
                 "credit": credit, "spec": {"engine": "piper", "voice": vid, "model": model, "speaker": speaker}}


def _credit(who, kind):
    return f"Voice: {who}, CC {kind} 4.0"


def _super(style, gender, note):
    return "st_" + style, {"name": f"{'Frau' if gender == 'f' else 'Mann'} {style[1]}", "gender": gender,
                           "langs": SUPER_LANGS, "ai_label": True, "package": "supertonic",
                           "license": "Supertonic 3, OpenRAIL-M (Video als KI-Stimme kennzeichnen)", "note": note,
                           "spec": {"engine": "supertonic", "voice": "st_" + style, "style": style}}


# Sprachen von Qwen3-TTS und wie das Modell sie nennt
QWEN_LANGS = {"de": "German", "en": "English", "es": "Spanish", "fr": "French", "it": "Italian", "pt": "Portuguese",
              "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese"}
FILM_VOICE = {"voice": "qw_tief", "speed": 1.12}      # Erzähler im Stil „Film“, solange niemand eine andere Stimme wählt
QWEN_READY = "qwen-env/fertig.txt"      # gibt es erst, wenn die Umgebung vollständig ist


def _qwen(vid, name, gender, ref, note):
    return vid, {"name": name, "gender": gender, "langs": list(QWEN_LANGS), "license": "Qwen3-TTS, Apache 2.0",
                 "note": note, "package": "qwen", "ai_label": True,
                 "spec": {"engine": "qwen", "voice": vid, "ref": ref}}


VOICES = dict([
    _super("F1", "f", "mittel"), _super("F2", "f", "hell"), _super("F3", "f", "ruhig"),
    _super("F4", "f", "schnell"), _super("F5", "f", "tief"),
    _super("M1", "m", "hell"), _super("M2", "m", "tief"), _super("M3", "m", "schnell"),
    _super("M4", "m", "mittel"), _super("M5", "m", "sehr tief"),
    _qwen("qw_mann", "Jonas", "m", "mann", "warm, natürlich, braucht Nvidia-Karte"),
    _qwen("qw_tief", "Ben, Erzähler", "m", "tief", "tief, spannend, braucht Nvidia-Karte"),
    _qwen("qw_jung", "Finn, Erzähler", "m", "jung", "jung, leise und angespannt, braucht Nvidia-Karte"),
    _qwen("qw_hell", "Nils, Erzähler", "m", "hell", "hell, dramatisch, braucht Nvidia-Karte"),
    _qwen("qw_mia", "Mia, Erzählerin", "f", "frau2", "jung, geheimnisvoll, braucht Nvidia-Karte"),
    _qwen("qw_frau", "Lena", "f", "frau", "warm, natürlich, braucht Nvidia-Karte"),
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
    # Sprachen, die Supertonic nicht kann. Bei den Google-Stimmen sind in einer Datei viele Sprecher.
    _piper("af_0", "Afrikaans 1", "f", "af_ZA-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 32", "BY-SA")),
    _piper("af_1", "Afrikaans 2", "f", "af_ZA-google-medium", "", "CC BY-SA 4.0", 1, _credit("Google, OpenSLR 32", "BY-SA")),
    _piper("bn_1", "Bengalisch 1", "m", "bn_BD-google-medium", "", "CC BY-SA 4.0", 1, _credit("Google, OpenSLR 37", "BY-SA")),
    _piper("bn_2", "Bengalisch 2", "m", "bn_BD-google-medium", "", "CC BY-SA 4.0", 2, _credit("Google, OpenSLR 37", "BY-SA")),
    _piper("ca_ona", "Ona", "f", "ca_ES-upc_ona-medium", "", "CC BY-SA 3.0 ES", None, "Voice: UPC Festcat, CC BY-SA 3.0 ES"),
    _piper("cy_1", "Nordwales Frau", "f", "cy_GB-bu_tts-medium", "", "CC BY 4.0", 1, _credit("Bangor University", "BY")),
    _piper("cy_2", "Nordwales Mann", "m", "cy_GB-bu_tts-medium", "", "CC BY 4.0", 2, _credit("Bangor University", "BY")),
    _piper("eu_maider", "Maider", "f", "eu_ES-maider-medium", "", "CC BY 4.0", None, _credit("Maider, itzune", "BY")),
    _piper("eu_antton", "Antton", "m", "eu_ES-antton-medium", "", "CC BY 4.0", None, _credit("Antton, itzune", "BY")),
    _piper("fa_ganji", "Ganji", "m", "fa_IR-ganji-medium", "", "CC0"),
    _piper("gu_0", "Gujarati Frau", "f", "gu_IN-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 78", "BY-SA")),
    _piper("gu_18", "Gujarati Mann", "m", "gu_IN-google-medium", "", "CC BY-SA 4.0", 18, _credit("Google, OpenSLR 78", "BY-SA")),
    _piper("is_dilja", "Diljá", "f", "is_IS-talromur-medium", "", "CC BY 4.0", 2, _credit("Talrómur", "BY")),
    _piper("is_alfur", "Álfur", "m", "is_IS-talromur-medium", "", "CC BY 4.0", 3, _credit("Talrómur", "BY")),
    _piper("kk_f3", "Kasachisch Frau", "f", "kk_KZ-issai-high", "", "CC BY 4.0", 2, _credit("ISSAI KazakhTTS2", "BY")),
    _piper("kk_m2", "Kasachisch Mann", "m", "kk_KZ-issai-high", "", "CC BY 4.0", 0, _credit("ISSAI KazakhTTS2", "BY")),
    _piper("kn_0", "Kannada Frau", "f", "kn_IN-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 79", "BY-SA")),
    _piper("kn_21", "Kannada Mann", "m", "kn_IN-google-medium", "", "CC BY-SA 4.0", 21, _credit("Google, OpenSLR 79", "BY-SA")),
    _piper("ml_0", "Malayalam Frau", "f", "ml_IN-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 63", "BY-SA")),
    _piper("ml_21", "Malayalam Mann", "m", "ml_IN-google-medium", "", "CC BY-SA 4.0", 21, _credit("Google, OpenSLR 63", "BY-SA")),
    _piper("mr_3", "Marathi 1", "f", "mr_IN-google-medium", "", "CC BY-SA 4.0", 3, _credit("Google, OpenSLR 64", "BY-SA")),
    _piper("mr_0", "Marathi 2", "f", "mr_IN-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 64", "BY-SA")),
    _piper("ne_0", "Nepalesisch Frau", "f", "ne_NP-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 43", "BY-SA")),
    _piper("ne_chitwan", "Chitwan", "m", "ne_NP-chitwan-medium", "", "CC0"),
    _piper("no_talesyntese", "Talesyntese", "m", "no_NO-talesyntese-medium", "", "CC0"),
    _piper("no_ksv", "Nationalbibliothek", "f", "no_NO-nvcc-medium", "undeutlicher", "CC0", 1),
    _piper("si_0", "Singhalesisch 1", "f", "si_LK-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 30", "BY-SA")),
    _piper("si_3", "Singhalesisch 2", "f", "si_LK-google-medium", "", "CC BY-SA 4.0", 3, _credit("Google, OpenSLR 30", "BY-SA")),
    _piper("sq_edon", "Edon", "m", "sq_AL-edon-medium", "", "CC0"),
    _piper("ta_1", "Tamil Frau", "f", "ta_IN-google-medium", "", "CC BY-SA 4.0", 1, _credit("Google, OpenSLR 65", "BY-SA")),
    _piper("ta_24", "Tamil Mann", "m", "ta_IN-google-medium", "", "CC BY-SA 4.0", 24, _credit("Google, OpenSLR 65", "BY-SA")),
    _piper("te_0", "Telugu Frau", "f", "te_IN-google-medium", "", "CC BY-SA 4.0", 0, _credit("Google, OpenSLR 66", "BY-SA")),
    _piper("te_24", "Telugu Mann", "m", "te_IN-google-medium", "", "CC BY-SA 4.0", 24, _credit("Google, OpenSLR 66", "BY-SA")),
    _piper("zh_chaowen", "Chaowen", "m", "zh_CN-chaowen-medium", "", "CC0"),
])
FALLBACK_VOICE = {"de": {"voice": "de_thorsten", "speed": 1.1}, "en": {"voice": "am_michael", "speed": 1.12}}

# Was für eine Stimme geladen werden muss. Größe in MB.
HF = "https://huggingface.co"
PIPER_MB = {"google": 77, "bu_tts": 77, "talromur": 77, "nvcc": 77, "thorsten_emotional": 77, "issai": 128}   # sonst 63
PACKAGES = {
    "kokoro": {"name": "Kokoro (Englisch)", "mb": 354, "license": "Apache 2.0", "url": f"{HF}/hexgrad/Kokoro-82M"},
    "supertonic": {"name": "Supertonic 3 (31 Sprachen in einem Paket)", "mb": 400,
                   "license": "OpenRAIL-M, Videos als KI-Stimme kennzeichnen",
                   "url": f"{HF}/Supertone/supertonic-3/blob/main/LICENSE"},
    "qwen": {"name": "Qwen3-TTS (natürlicher, 10 Sprachen, für Nvidia-Karten)", "mb": 7600, "license": "Apache 2.0",
             "url": f"{HF}/Qwen/Qwen3-TTS-12Hz-1.7B-Base"},
}
_NAMES = {"upc_ona": "Ona", "bu_tts": "Universität Bangor", "talromur": "Talrómur", "issai": "ISSAI",
          "nvcc": "Nationalbibliothek", "thorsten_emotional": "Thorsten mit Gefühl"}
for _v in VOICES.values():
    if _v["spec"]["engine"] == "piper":
        _m, (_l, _s, _q) = _v["package"], _v["package"].split("-")
        PACKAGES.setdefault(_m, {
            "name": f"{LANGS[_v['langs'][0]]} ({_NAMES.get(_s, _s.title())})", "mb": PIPER_MB.get(_s, 63),
            "license": _v["license"], "url": f"{HF}/rhasspy/piper-voices/blob/main/{_l[:2]}/{_l}/{_s}/{_q}/MODEL_CARD"})

# Ehrliche Hinweise zur Qualität. Grundlage: Jede Sprache wurde vorgelesen und mit einer Spracherkennung (Whisper large-v3
# turbo) zurückgelesen. Das prüft die Verständlichkeit, nicht ob es natürlich klingt. Sprachen ohne Eintrag: höchstens
# etwa jedes zehnte Zeichen falsch.
_WEAK = "Schwächere Qualität: Die Spracherkennung hat {} Bitte vor dem Veröffentlichen jemanden anhören lassen, der die Sprache spricht."
QUALITY = {
    **{k: _WEAK.format("einige Wörter falsch verstanden.") for k in ("is", "kn", "mr", "ne", "sq")},
    **{k: _WEAK.format("viele Wörter falsch verstanden.") for k in ("bn", "ta")},
    **{k: _WEAK.format("den Text nur ungefähr und in fremder Schrift erkannt.") for k in ("gu", "ml", "te")},
    "si": "Unsichere Qualität: Die Spracherkennung konnte diese Sprache nicht zuverlässig prüfen. Bitte vor dem "
          "Veröffentlichen jemanden anhören lassen, der die Sprache spricht.",
}


def voices_for(lang):
    return [v for v, x in VOICES.items() if lang in x["langs"]]


def packages_for(lang):
    return list(dict.fromkeys(VOICES[v]["package"] for v in voices_for(lang)))


def package_files(pkg):
    """Dateien eines Pakets, relativ zum Modell-Ordner."""
    if pkg == "kokoro":
        return ["kokoro-v1.0.onnx", "voices-v1.0.bin"]
    if pkg == "supertonic":
        return ["supertonic-3/onnx/" + f for f in ("duration_predictor.onnx", "text_encoder.onnx", "vector_estimator.onnx",
                                                   "vocoder.onnx", "tts.json", "unicode_indexer.json")]
    if pkg == "qwen":
        return ["qwen3-tts/" + f for f in (
            "config.json", "generation_config.json", "merges.txt", "vocab.json", "tokenizer_config.json",
            "preprocessor_config.json", "speech_tokenizer/config.json", "speech_tokenizer/configuration.json",
            "speech_tokenizer/preprocessor_config.json", "speech_tokenizer/model.safetensors", "model.safetensors")
        ] + [QWEN_READY]
    return [f"piper/{pkg}.onnx.json", f"piper/{pkg}.onnx"]


def installed(models_dir, pkg):
    return all(os.path.isfile(os.path.join(models_dir, *f.split("/"))) for f in package_files(pkg))


def expand(voice, lang):
    """{voice: st_F1, speed: 1.2} -> vollständige Angaben für rvf/tts.py. Unbekannte Stimmen bleiben, wie sie sind."""
    voice = dict(voice)
    if voice.get("voice") in VOICES:
        voice = {**voice, **VOICES[voice["voice"]]["spec"]}
    if voice.get("engine") in ("supertonic", "qwen"):
        voice["lang"] = lang
    return voice


def _available(voice, lang, models_dir):
    """Fehlt das Paket der Stimme, aber eine andere Stimme dieser Sprache ist schon da: die nehmen (möglichst gleiches
    Geschlecht). So geht jede Sprache ohne Download, sobald irgendeine Stimme dafür geladen ist."""
    info = VOICES.get(voice.get("voice"))
    if not info or not models_dir or installed(models_dir, info["package"]):
        return voice
    have = [v for v in voices_for(lang) if installed(models_dir, VOICES[v]["package"])]
    have.sort(key=lambda v: VOICES[v]["gender"] != info["gender"])
    return {"voice": have[0], "speed": min(voice.get("speed", 1.1), 1.2)} if have else voice


def _fallback_voice(prof, lang):
    """Ohne eigene Einstellung: die Stimme des Profils für Deutsch, wenn sie die Sprache auch kann (Supertonic),
    sonst die erste Stimme der Sprache."""
    if lang in FALLBACK_VOICE:
        return FALLBACK_VOICE[lang]
    de = (prof.get("de") or {}).get("voice") or {}
    if lang in VOICES.get(de.get("voice"), {}).get("langs", ()):
        return de
    return {"voice": voices_for(lang)[0], "speed": 1.1}


def profile_voice(prof, lang, models_dir=None):
    """Stimme des Profils für diese Sprache: `voice` gilt für die Profilsprache (Standard en), sonst `<sprache>: {voice: …}`.
    models_dir: dann werden schon geladene Stimmen bevorzugt."""
    own = prof.get("language", DEFAULT) == lang
    voice = prof.get("voice") if own else (prof.get(lang) or {}).get("voice")
    return expand(_available(voice or _fallback_voice(prof, lang), lang, models_dir), lang)


def default_voice(prof, lang, models_dir, visual=""):
    """Stimme ohne eigene Auswahl: im Stil „Film“ der tiefe Erzähler, wenn er geladen ist, sonst die des Profils."""
    info = VOICES[FILM_VOICE["voice"]]
    if visual == "film" and lang in info["langs"] and installed(models_dir, info["package"]):
        return expand(FILM_VOICE, lang)
    return profile_voice(prof, lang, models_dir)


def resolve_voice(prof, lang, voice_id=None, speed=None, log=None, models_dir=None):
    voice = profile_voice(prof, lang, models_dir)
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


def partner(voice, lang, women, models_dir):
    """Zweite Stimme für wörtliche Rede: gleiche Technik und Sprache, passendes Geschlecht, nie die Stimme des Erzählers. None = gibt es nicht."""
    gender = "f" if women else "m"
    for vid, v in VOICES.items():
        if v["spec"]["engine"] == voice.get("engine") and v["gender"] == gender and lang in v["langs"] and vid != voice.get("voice") \
                and installed(models_dir, v["package"]):
            return expand({"voice": vid, "speed": voice.get("speed", 1.0)}, lang)
    return None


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


@lru_cache(1)
def _identifier():
    from py3langid import langid
    ident = langid.LanguageIdentifier.from_model_file(langid.MODEL_FILE)
    ident.set_languages([k for k in (*LANGS, "nb", "nn") if k in ident.nb_classes])
    return ident


def detect(text):
    """Sprache eines Textes. Kurze lateinische Texte zuerst über häufige deutsche und englische Wörter, sonst mit
    py3langid. Im Zweifel Englisch."""
    text = text[:6000]
    toks = re.findall(r"[^\W\d_]+", text.lower())
    n = {k: sum(w in ws for w in toks) for k, ws in WORDS.items()}
    if re.search(r"[äöüß]", text.lower()):
        n["de"] += 2
    simple = "de" if n["de"] > n["en"] else "en"
    if len(toks) < 3 and text.isascii():
        return simple
    try:
        lang = _identifier().classify(text)[0]
        return "no" if lang in ("nb", "nn") else lang
    except ImportError:      # Paket fehlt noch: wie früher nur Deutsch und Englisch
        return simple


def pick(lang, text):
    """Gewählte Sprache, oder bei "auto"/leer/unbekannt die Sprache des Textes."""
    return lang if lang in LANGS else detect(text)
