"""Text-to-Speech-Backends. Jeder Satz wird einzeln synthetisiert, dadurch kennen
wir die exakte Start-/Endzeit jedes Satzes (Basis für Wort-Untertitel).

kokoro      – lokal, kostenlos, sehr gute englische Stimmen (Standard)
piper       – lokal, kostenlos, eine Datei pro Stimme: Deutsch und rund 20 Sprachen, die Supertonic nicht kann
supertonic  – lokal, kostenlos, je fünf Frauen- und Männerstimmen für 31 Sprachen
qwen        – lokal, kostenlos, großes Modell für 10 Sprachen, sinnvoll mit Nvidia-Karte (rvf/qwen_worker.py)
elevenlabs  – Cloud, beste Qualität, kostenpflichtig (ELEVENLABS_API_KEY)
"""
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import urllib.request
import wave

import numpy as np
import soundfile as sf

from . import aussprache
from . import lang as langs
from . import vortrag

SR = 24000
_cache = {}
_loading = threading.RLock()
QUOTES = str.maketrans({c: '"' for c in "„“”«»"} | {c: "'" for c in "‚‘’"})
# Fester Stand der Piper-Stimmen, damit ein Download immer dieselben Dateien liefert.
PIPER_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/97f2183611472245675bc257b5849a85ad0e853e"

QWEN_URL = "https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/resolve/fd4b254389122332181a7c3db7f27e918eec64e3/"
QWEN_SHA = {"qwen3-tts/model.safetensors": "38fc7fc51c5e776e840414b6fd443962e9411b9654888fd7913e4da643cb857c",
            "qwen3-tts/speech_tokenizer/model.safetensors":
                "836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258"}


def _resample(audio, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return audio.astype(np.float32)
    n = int(len(audio) * sr_out / sr_in)
    if sr_in > sr_out:      # über die Frequenzen umrechnen: einfaches Interpolieren macht S-Laute rau
        spec = np.fft.rfft(audio)[:n // 2 + 1]
        return (np.fft.irfft(spec, n) * (n / len(audio))).astype(np.float32)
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
        text = aussprache.respell(text.translate(QUOTES), voice.get("lang", "en"))
        for c in self.tts.model.text_processor.validate_text(text)[1]:
            text = text.replace(c, " ")
        text = text.strip()
        if not any(c.isalnum() for c in text):
            return np.zeros(int(0.3 * SR), dtype=np.float32)
        wav, _ = self.tts.synthesize(text, voice_style=self.styles[name], lang=voice.get("lang", "en"),
                                     speed=voice.get("speed", 1.0))
        return _resample(np.asarray(wav, dtype=np.float32).reshape(-1), self.tts.sample_rate)


def stretch(audio, speed):
    """Tempo ändern, ohne die Tonhöhe zu ändern (für Stimmen ohne eigenen Tempo-Regler)."""
    if abs(speed - 1) < 0.02:
        return audio
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", f"atempo={min(max(speed, 0.5), 2):.3f}", "-f", "f32le", "-"],
                         input=audio.astype("<f4").tobytes(), stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float32)


STIMMEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stimmen")


def qwen_python(models_dir):
    return os.path.join(models_dir, "qwen-env", *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))


class QwenTTS:
    """Die Stimmen sind erfunden: Eine kurze Vorlage aus rvf/stimmen/ (selbst mit Qwen3-TTS VoiceDesign erzeugt) legt
    fest, wie sie klingen."""

    def __init__(self, models_dir):
        if not langs.installed(models_dir, "qwen"):
            raise RuntimeError("Die Qwen-Stimme ist noch nicht geladen. Bitte unter „Einrichtung“ laden.")
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        self.lock = threading.Lock()      # Hörprobe und Auftrag dürfen sich nicht in die Quere kommen
        self.log = tempfile.TemporaryFile()
        self.p = subprocess.Popen([qwen_python(models_dir), os.path.join(os.path.dirname(STIMMEN), "qwen_worker.py"),
                                   os.path.join(models_dir, "qwen3-tts")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=self.log, text=True, encoding="utf-8", **kw)
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(STIMMEN, "vorlagen.json"), encoding="utf-8") as f:
            self.refs = json.load(f)
        self._answer()

    def _answer(self):
        line = self.p.stdout.readline()
        if not line:
            self.log.seek(0)
            tail = self.log.read().decode("utf-8", "replace").strip().splitlines()[-1:]
            self.close()
            raise RuntimeError(f"Die Qwen-Stimme ist abgestürzt: {' '.join(tail)}")
        r = json.loads(line)
        if "error" in r:
            if "OutOfMemory" in r["error"]:
                raise RuntimeError("Der Grafikspeicher reicht gerade nicht für die Qwen-Stimme. Bitte andere Programme "
                                   "schließen, die die Grafikkarte benutzen.")
            raise RuntimeError(f"Qwen-Stimme: {r['error']}")
        return r

    def synth(self, text, voice):
        with self.lock:
            audio = self._synth(text, voice)
        return stretch(audio, voice.get("speed", 1.0))

    def _synth(self, text, voice):
        out = os.path.join(self.tmp.name, "satz.wav")
        self.p.stdin.write(json.dumps({"text": text, "language": langs.QWEN_LANGS[voice.get("lang", "de")], "out": out,
                                       "ref": os.path.join(STIMMEN, voice["ref"] + ".flac"),
                                       "ref_text": self.refs[voice["ref"]]}) + "\n")
        self.p.stdin.flush()
        self._answer()
        audio, sr = sf.read(out, dtype="float32")
        return _resample(audio, sr)

    def close(self):
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()
        self.tmp.cleanup()
        self.log.close()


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
    with _loading:
        return _get_engine(voice, models_dir)


def _get_engine(voice, models_dir):
    model = voice.get("model") or voice.get("voice")
    key = (voice["engine"], model if voice["engine"] == "piper" else None)
    if key == ("qwen", None) and key in _cache and _cache[key].p.poll() is not None:
        del _cache[key]      # abgestürzt: neu starten
    if key not in _cache:
        if voice["engine"] == "kokoro":
            _cache[key] = KokoroTTS(models_dir)
        elif voice["engine"] == "piper":
            _cache[key] = PiperTTS(models_dir, model)
        elif voice["engine"] == "supertonic":
            _cache[key] = SupertonicTTS(models_dir)
        elif voice["engine"] == "qwen":
            _cache[key] = QwenTTS(models_dir)
        elif voice["engine"] == "elevenlabs":
            _cache[key] = ElevenLabsTTS()
        else:
            raise ValueError(f"Unbekannte TTS-Engine: {voice['engine']}")
    return _cache[key]


def release():
    """Gibt den Grafikspeicher frei: beendet den Prozess der Qwen-Stimme. Beim nächsten Satz startet er neu."""
    eng = _cache.pop(("qwen", None), None)
    if eng:
        with eng.lock:
            eng.close()


def trim_silence(audio, thresh=0.01, pad=int(0.03 * SR)):
    idx = np.where(np.abs(audio) > thresh)[0]
    if len(idx) == 0:
        return audio
    return audio[max(0, idx[0] - pad): min(len(audio), idx[-1] + pad)]


# Diese Stimmen betonen besser, wenn sie mehrere Sätze am Stück sprechen.
GROUP_CHARS = {"supertonic": 280, "qwen": 280}


def groups(sents, limit):
    """Fasst aufeinanderfolgende Sätze zu Stücken von höchstens limit Zeichen zusammen: [[Nummer, ...], ...]"""
    out, n = [], 0
    for i, s in enumerate(sents):
        if out and n + 1 + len(s) <= limit:
            out[-1].append(i)
            n += 1 + len(s)
        else:
            out.append([i])
            n = len(s)
    return out


def split_at_pauses(audio, sents, min_gap=0.12):
    """Zerlegt am Stück gesprochene Sätze an den Sprechpausen: [(Audio, Pause danach), ...].
    None, wenn sich die Satzgrenzen nicht sicher zuordnen lassen."""
    if len(sents) == 1:
        return [(trim_silence(audio), None)]
    hop = SR // 100
    env = np.abs(audio[:len(audio) // hop * hop]).reshape(-1, hop).max(1)
    loud = np.where(env > max(0.01, 0.03 * env.max(initial=0)))[0]
    if len(loud) < 2:
        return None
    gaps = [(a + 1, b) for a, b in zip(loud, loud[1:]) if b - a - 1 >= min_gap * 100]
    first, last = loud[0], loud[-1] + 1
    chars = np.cumsum([len(s) for s in sents])
    want = first + (last - first) * chars[:-1] / chars[-1]      # hier müsste jeder Satz ungefähr enden
    room = max(100, 0.12 * (last - first))
    # beste Zuordnung in der richtigen Reihenfolge: nah an der erwarteten Stelle, lange Pausen bevorzugt
    best = {-1: (0.0, [])}
    for w in want:
        new = {}
        for g, (a, b) in enumerate(gaps):
            off = abs((a + b) / 2 - w)
            if off > room:
                continue
            prev = min((v for k, v in best.items() if k < g), key=lambda v: v[0], default=None)
            if prev:
                new[g] = (prev[0] + off / room - min(b - a, 60) / 40, prev[1] + [gaps[g]])
        best = new
    if not best:
        return None
    cuts = min(best.values(), key=lambda v: v[0])[1]
    pad = 3
    starts = [first] + [b for _, b in cuts]
    ends = [a for a, _ in cuts] + [last]
    pauses = [(b - a) / 100 - 2 * pad / 100 for a, b in cuts] + [None]
    return [(audio[max(0, a - pad) * hop:(b + pad) * hop], p) for a, b, p in zip(starts, ends, pauses)]


def speak(sents, voice, models_dir, pause, progress=None, breaks=()):
    """Spricht alle Sätze und gibt [(Audio, Pause danach), ...] zurück. Wo die Stimme es kann, werden mehrere Sätze am
    Stück gesprochen. Dann stimmt die Satzmelodie. Tempo und Pausen bestimmt rvf/vortrag.py, pause ist die kürzeste Pause zwischen zwei Sätzen,
    breaks sind die Sätze, mit denen ein Absatz beginnt."""
    eng, out, plan = get_engine(voice, models_dir), [], vortrag.score(sents, breaks)
    for idx in groups(sents, GROUP_CHARS.get(voice["engine"], 0)):
        part = [sents[i] for i in idx]
        clips = split_at_pauses(eng.synth(" ".join(part), voice), part) or \
            [(trim_silence(eng.synth(s, voice)), None) for s in part]
        out += [(stretch(a, plan[i][0]), max(pause, plan[i][1])) for i, (a, _) in zip(idx, clips)]
        if progress:
            progress(len(out) / len(sents))
    return out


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
    if pkg == "qwen":
        return [(f, QWEN_URL + f.removeprefix("qwen3-tts/")) for f in langs.package_files(pkg) if f != langs.QWEN_READY]
    lang, speaker, quality = pkg.split("-")
    root = f"{PIPER_URL}/{lang[:2]}/{lang}/{speaker}/{quality}/"
    return [("piper/" + f, root + f) for f in (f"{pkg}.onnx.json", f"{pkg}.onnx")]


def download_german(models_dir):
    """Für install.sh/install.ps1: die kleine deutsche Stimme vorab laden. Alles andere lädt man im Programm per Klick."""
    ensure_piper(models_dir, "de_DE-thorsten-medium")


if __name__ == "__main__":   # python -m rvf.tts <models-ordner>
    import sys
    download_german(sys.argv[1])
