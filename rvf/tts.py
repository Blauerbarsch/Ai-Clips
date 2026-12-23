"""Text-to-Speech-Backends. Jeder Satz wird einzeln synthetisiert, dadurch kennen
wir die exakte Start-/Endzeit jedes Satzes (Basis für Wort-Untertitel).

kokoro      – lokal, kostenlos, sehr gute englische Stimmen (Standard)
piper       – lokal, kostenlos, viele Sprachen inkl. Deutsch
elevenlabs  – Cloud, beste Qualität, kostenpflichtig (ELEVENLABS_API_KEY)
"""
import io
import json
import os
import urllib.request
import wave

import numpy as np
import soundfile as sf

SR = 24000
_cache = {}


def _resample(audio, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return audio.astype(np.float32)
    n = int(len(audio) * sr_out / sr_in)
    return np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)


class KokoroTTS:
    def __init__(self, models_dir):
        from kokoro_onnx import Kokoro
        self.k = Kokoro(os.path.join(models_dir, "kokoro-v1.0.onnx"), os.path.join(models_dir, "voices-v1.0.bin"))

    def synth(self, text, voice):
        audio, sr = self.k.create(text, voice=voice["voice"], speed=voice.get("speed", 1.0),
                                  lang=voice.get("lang", "en-us"))
        return _resample(audio, sr)


class PiperTTS:
    def __init__(self, models_dir, name):
        from piper import PiperVoice
        self.v = PiperVoice.load(os.path.join(models_dir, "piper", f"{name}.onnx"))

    def synth(self, text, voice):
        from piper import SynthesisConfig
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            self.v.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=1.0 / voice.get("speed", 1.0)))
        buf.seek(0)
        audio, sr = sf.read(buf, dtype="float32")
        return _resample(audio, sr)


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
    key = (voice["engine"], voice.get("voice") if voice["engine"] == "piper" else None)
    if key not in _cache:
        if voice["engine"] == "kokoro":
            _cache[key] = KokoroTTS(models_dir)
        elif voice["engine"] == "piper":
            _cache[key] = PiperTTS(models_dir, voice["voice"])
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
