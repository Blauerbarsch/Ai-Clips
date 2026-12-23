"""Text-to-Speech-Backends. Jeder Satz wird einzeln synthetisiert, dadurch kennen
wir die exakte Start-/Endzeit jedes Satzes (Basis für Wort-Untertitel).

kokoro      – lokal, kostenlos, sehr gute englische Stimmen (Standard)
piper       – lokal, kostenlos, eine Datei pro Stimme: Deutsch und rund 20 Sprachen, die Supertonic nicht kann
supertonic  – lokal, kostenlos, je fünf Frauen- und Männerstimmen für 31 Sprachen
elevenlabs  – Cloud, beste Qualität, kostenpflichtig (ELEVENLABS_API_KEY)
"""
import io
import json
import os
import shutil
import urllib.request
import wave

import numpy as np
import soundfile as sf

from . import lang as langs

SR = 24000
_cache = {}
QUOTES = str.maketrans({c: '"' for c in "„“”«»"} | {c: "'" for c in "‚‘’"})
# Fester Stand der Piper-Stimmen, damit ein Download immer dieselben Dateien liefert.
PIPER_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/97f2183611472245675bc257b5849a85ad0e853e"


def _resample(audio, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return audio.astype(np.float32)
    n = int(len(audio) * sr_out / sr_in)
    return np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)


def _espeak_data(path, name):
    """Aussprache-Daten für eSpeak. Unter Windows kann eSpeak Ordner mit Umlauten (C:\\Users\\Jörg) nicht öffnen: dann den
    kurzen Windows-Namen nehmen oder, wenn es keinen gibt, eine Kopie (20 MB) unter C:\\ProgramData anlegen."""
    path = str(path)
    if os.name != "nt" or path.isascii():
        return path
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    if ctypes.windll.kernel32.GetShortPathNameW(path, buf, len(buf)) and buf.value.isascii():
        return buf.value
    version = os.path.getsize(os.path.join(path, "phondata"))    # nach einem Update passt die alte Kopie nicht mehr
    dest = os.path.join(os.environ.get("ProgramData") or "C:\\ProgramData", "AI Clips", f"{name}-{version}", "espeak-ng-data")
    if not os.path.isfile(os.path.join(dest, "phontab")):
        tmp = f"{dest}.{os.getpid()}"
        shutil.copytree(path, tmp, dirs_exist_ok=True)
        try:
            os.rename(tmp, dest)
        except OSError:     # ein zweiter Prozess war schneller
            shutil.rmtree(tmp, ignore_errors=True)
    return dest


class KokoroTTS:
    def __init__(self, models_dir):
        import espeakng_loader
        from kokoro_onnx import EspeakConfig, Kokoro
        self.k = Kokoro(os.path.join(models_dir, "kokoro-v1.0.onnx"), os.path.join(models_dir, "voices-v1.0.bin"),
                        espeak_config=EspeakConfig(data_path=_espeak_data(espeakng_loader.get_data_path(), "kokoro")))

    def synth(self, text, voice):
        audio, sr = self.k.create(text, voice=voice["voice"], speed=voice.get("speed", 1.0),
                                  lang=voice.get("lang", "en-us"))
        return _resample(audio, sr)


def _piper_module():
    try:
        import piper_tts as mod   # neuer Name des Moduls
    except ImportError:
        import piper as mod
    return mod


def ensure_piper(models_dir, name):
    """Lädt eine Piper-Stimme beim ersten Gebrauch (60-80 MB) und gibt den Pfad zurück."""
    d = os.path.join(models_dir, "piper")
    path = os.path.join(d, f"{name}.onnx")
    lang, speaker, quality = name.split("-")
    for f in (f"{name}.onnx.json", f"{name}.onnx"):
        dest = os.path.join(d, f)
        if os.path.exists(dest):
            continue
        os.makedirs(d, exist_ok=True)
        tmp = f"{dest}.{os.getpid()}.part"
        try:
            with urllib.request.urlopen(f"{PIPER_URL}/{lang[:2]}/{lang}/{speaker}/{quality}/{f}", timeout=60) as r, \
                    open(tmp, "wb") as out:
                shutil.copyfileobj(r, out)
                size = r.headers.get("Content-Length")
            if size and os.path.getsize(tmp) != int(size):
                raise OSError("Download unvollständig")
            os.replace(tmp, dest)
        except Exception as e:
            raise RuntimeError(f"Stimme {name} konnte nicht geladen werden ({e}). Internetverbindung prüfen.") from e
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return path


class PiperTTS:
    def __init__(self, models_dir, name):
        mod = _piper_module()
        data = _espeak_data(os.path.join(os.path.dirname(mod.__file__), "espeak-ng-data"), "piper")
        self.v = mod.PiperVoice.load(ensure_piper(models_dir, name), espeak_data_dir=data)

    def synth(self, text, voice):
        SynthesisConfig = _piper_module().SynthesisConfig
        conf = SynthesisConfig(speaker_id=voice.get("speaker"), length_scale=1.0 / voice.get("speed", 1.0))
        if getattr(self.v.config.phoneme_type, "value", self.v.config.phoneme_type) == "pinyin":
            from . import chinese
            audio = self.v.phoneme_ids_to_audio(chinese.phoneme_ids(text, self.v.config.phoneme_id_map), conf)
            return _resample(np.asarray(audio, dtype=np.float32), self.v.config.sample_rate)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            self.v.synthesize_wav(text, w, syn_config=conf)
        buf.seek(0)
        audio, sr = sf.read(buf, dtype="float32")
        return _resample(audio, sr)


class SupertonicTTS:
    def __init__(self, models_dir):
        from supertonic import TTS
        # lädt beim ersten Gebrauch etwa 400 MB nach models/supertonic-3
        self.tts = TTS(model="supertonic-3", model_dir=os.path.join(models_dir, "supertonic-3"), auto_download=True)
        self.styles = {}

    def synth(self, text, voice):
        name = voice["style"]
        if name not in self.styles:
            self.styles[name] = self.tts.get_voice_style(voice_name=name)
        # „…“ und andere Zeichen, die Supertonic nicht kennt, brechen sonst das ganze Video ab
        text = text.translate(QUOTES)
        for c in self.tts.model.text_processor.validate_text(text)[1]:
            text = text.replace(c, " ")
        text = text.strip()
        if not any(c.isalnum() for c in text):
            return np.zeros(int(0.3 * SR), dtype=np.float32)
        wav, _ = self.tts.synthesize(text, voice_style=self.styles[name], lang=voice.get("lang", "en"),
                                     speed=voice.get("speed", 1.0))
        return _resample(np.asarray(wav, dtype=np.float32).reshape(-1), self.tts.sample_rate)


class ElevenLabsTTS:
    def synth(self, text, voice):
        key = os.environ["ELEVENLABS_API_KEY"]
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice['voice']}?output_format=pcm_24000"
        body = json.dumps({"text": text, "model_id": voice.get("model", "eleven_multilingual_v2"),
                           "voice_settings": {"stability": 0.5, "similarity_boost": 0.75,
                                              "speed": voice.get("speed", 1.0)}}).encode()
        req = urllib.request.Request(url, data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            pcm = np.frombuffer(r.read(), dtype=np.int16)
        return pcm.astype(np.float32) / 32768.0


def get_engine(voice, models_dir):
    model = voice.get("model") or voice.get("voice")
    key = (voice["engine"], model if voice["engine"] == "piper" else None)
    if key not in _cache:
        if voice["engine"] == "kokoro":
            _cache[key] = KokoroTTS(models_dir)
        elif voice["engine"] == "piper":
            _cache[key] = PiperTTS(models_dir, model)
        elif voice["engine"] == "supertonic":
            _cache[key] = SupertonicTTS(models_dir)
        elif voice["engine"] == "elevenlabs":
            _cache[key] = ElevenLabsTTS()
        else:
            raise ValueError(f"Unbekannte TTS-Engine: {voice['engine']}")
    return _cache[key]


def trim_silence(audio, thresh=0.01, pad=int(0.03 * SR)):
    idx = np.where(np.abs(audio) > thresh)[0]
    if len(idx) == 0:
        return audio
    return audio[max(0, idx[0] - pad): min(len(audio), idx[-1] + pad)]


def narrate(segments, voice, models_dir, pauses):
    """segments: Liste von Texten. pauses: Pause (s) nach jedem Segment.
    Gibt (audio, [(start, end, text), ...]) zurück."""
    eng = get_engine(voice, models_dir)
    chunks, timeline, t = [], [], 0.0
    for text, pause in zip(segments, pauses):
        a = trim_silence(eng.synth(text, voice))
        dur = len(a) / SR
        timeline.append((t, t + dur, text))
        chunks.append(a)
        chunks.append(np.zeros(int(pause * SR), dtype=np.float32))
        t += dur + pause
    audio = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
    peak = np.max(np.abs(audio)) or 1.0
    return (audio / peak * 0.89).astype(np.float32), timeline


def package_urls(pkg):
    """[(Datei im Modell-Ordner, Adresse)] für ein Stimmenpaket aus lang.PACKAGES (Piper oder Supertonic)."""
    if pkg == "supertonic":
        from supertonic.config import get_model_repo, get_model_revision
        root = f"https://huggingface.co/{get_model_repo('supertonic-3')}/resolve/{get_model_revision('supertonic-3')}/"
        files = [f.removeprefix("supertonic-3/") for f in langs.package_files(pkg)]
        styles = [f"voice_styles/{s}{n}.json" for s in "FM" for n in range(1, 6)]
        return [("supertonic-3/" + f, root + f) for f in ["LICENSE", "config.json"] + styles + files]
    lang, speaker, quality = pkg.split("-")
    root = f"{PIPER_URL}/{lang[:2]}/{lang}/{speaker}/{quality}/"
    return [("piper/" + f, root + f) for f in (f"{pkg}.onnx.json", f"{pkg}.onnx")]


def download_german(models_dir):
    """Für install.sh/install.ps1: die kleine deutsche Stimme vorab laden. Alles andere lädt man im Programm per Klick."""
    ensure_piper(models_dir, "de_DE-thorsten-medium")


if __name__ == "__main__":   # python -m rvf.tts <models-ordner>
    import sys
    download_german(sys.argv[1])
