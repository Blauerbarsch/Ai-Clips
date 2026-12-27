"""Einrichthilfe: prüft alles, was AI Clips braucht, und installiert oder repariert es auf Knopfdruck.

- check():  Liste mit Ampel (ok | warn | bad), einfacher Erklärung und passenden Knöpfen. Verändert nichts.
- run():    führt die gewählten Schritte nacheinander im Hintergrund aus, mit Fortschritt, Protokoll und Abbrechen.
- Große Downloads starten nie von allein. Jeder Schritt nennt vorher Größe, Zielordner und Lizenz.
- 2D-Comic-Videos gehen, sobald die nötigen Teile da sind. Die freiwilligen laden daneben weiter.
- Weitere Teile melden sich in einem eigenen Modul an, siehe PARTS.
- Vorhandene Installationen (ComfyUI, Modelle, Stimmen) werden erkannt und mitbenutzt, nie überschrieben.
- Das Sprachmodell richtet rvf/setup_llm.py ein. Gestartet wird es nur bei Bedarf (rvf/ollama_service.py).

POST /api/setup/check   {}                 -> Zustand
POST /api/setup/run     {"ids": [...]}     -> startet die Schritte
POST /api/setup/status  {}                 -> Fortschritt
POST /api/setup/cancel  {}
POST /api/setup/seen    {}                 -> Begrüßung nicht mehr von selbst öffnen
"""
import glob
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request
import zipfile

from . import comfy, lang, llm, tts, updater

NT = os.name == "nt"
STATE_FILE = os.path.join(os.path.expanduser("~"), ".config", "ai-clips", "setup.json")
MARKER = ".ai-clips-install.json"      # liegt nur in einem ComfyUI, das die Einrichthilfe selbst angelegt hat
NODE_MIN = 20
# Eigene Module für weitere Teile: rvf/<name>.py (fehlt die Datei, wird sie übergangen) mit
#   check(base, cfg) -> _item(...) oder Liste davon. Gleiche id wie ein eingebauter Eintrag ersetzt diesen.
#       Je _action(...) in actions gibt es einen eigenen Haken; auto = vorausgewählt, needs = wird mit ausgewählt.
#   STEPS = {"id": (funktion, "Name")} mit funktion(task, base, cfg), bei Aktionen "id:zusatz" auch mit zusatz als Text.
#       Darin: task.label, task.pct, task.say(), task.alive() (regelmäßig, für „Abbrechen“), _run(), _download(), SetupError.
PARTS = ["setup_llm", "film"]
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO = {  # Datei: (Bytes, SHA-256)
    "kokoro-v1.0.onnx": (325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
COMFY_REPO = "https://github.com/Comfy-Org/ComfyUI.git"
TORCH_INDEX = "https://download.pytorch.org/whl/cu130"
# Bibliotheken, die der Render-Browser unter Linux braucht (Debian/Ubuntu-Namen)
BROWSER_LIBS = ["libnss3", "libdbus-1-3", "libatk1.0-0", "libatk-bridge2.0-0", "libcups2", "libgbm1", "libasound2",
                "libxrandr2", "libxkbcommon0", "libxfixes3", "libxcomposite1", "libxdamage1", "libpango-1.0-0",
                "libcairo2"]
HF = "https://huggingface.co"
# Freiwillige ComfyUI-Modelle zu den mitgelieferten Workflows. Feste Version, Größe und Prüfsumme von Hugging Face.
MODELS = {
    "flux": {
        "name": "Flux.1 schnell (Bilder)", "license": "Apache 2.0", "url": f"{HF}/black-forest-labs/FLUX.1-schnell",
        "repo": "Comfy-Org/Flux-1-Schnell", "rev": "d31e04067066d92c55ece2b01748dcc337725d7a",
        "files": [("checkpoints", "flux1-schnell-fp8.safetensors", 17236328572,
                   "ead426278b49030e9da5df862994f25ce94ab2ee4df38b556ddddb3db093bf72")]},
    "wan": {
        "name": "Wan 2.2 5B (Bild zu Video)", "license": "Apache 2.0", "url": f"{HF}/Wan-AI/Wan2.2-TI2V-5B",
        "repo": "Comfy-Org/Wan-2.2", "rev": "5df3a4a3ed0628002308022198249dbbbd045d09",
        "files": [("diffusion_models", "split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors", 9999658848,
                   "456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e"),
                  ("text_encoders", "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", 6735906897,
                   "c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68"),
                  ("vae", "split_files/vae/wan2.2_vae.safetensors", 1409400960,
                   "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156")]},
    "wan14": {      # rvf/clips.py, workflows/wan22_14b_i2v.json
        "name": "Wan 2.2 14B (KI-Clips in „Erstellen“)", "license": "Apache 2.0", "url": f"{HF}/Wan-AI/Wan2.2-I2V-A14B",
        "repo": "Comfy-Org/Wan-2.2", "rev": "5df3a4a3ed0628002308022198249dbbbd045d09",
        "files": [("diffusion_models", "split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", 14294742832,
                   "6122e79d55e0f235698d11d657f3b196c5273c830da00b2b013c5a048d5e6a42"),
                  ("diffusion_models", "split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", 14294742832,
                   "5471a457b6ac404202a5fbe6c11595a3d5641fc766b00f38763f72303fffc21e"),
                  ("loras", "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", 1226977424,
                   "d176c808d6fc461999b68e321efcb7501b20b8c3797523ed0df14f7d1deff11e"),
                  ("loras", "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors", 1226977424,
                   "024f21de095bc8fad9809ded3e9e49a2e170dcf27075da8145ba7d60d8aab7f9"),
                  ("text_encoders", "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", 6735906897,
                   "c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68"),
                  ("vae", "split_files/vae/wan_2.1_vae.safetensors", 253815318,
                   "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b")]},
}


class SetupError(RuntimeError):
    """Meldung, die so in der Oberfläche stehen darf."""


class Cancelled(Exception):
    pass


# ---------------------------------------------------------------- Gemerktes (Auswahl von ComfyUI, Begrüßung, Probelauf)
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(**kw):
    s = {**load_state(), **kw}
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE_FILE)


def config_defaults():
    """Gewählter ComfyUI-Ordner für factory.load_cfg. config.local.yaml geht weiterhin vor."""
    st = load_state()
    c, g = st.get("comfy"), {}
    if isinstance(c, dict):
        g["comfy"] = {k: c[k] for k in ("dir", "start") if c.get(k)}
    if isinstance(st.get("draw_things"), bool):      # Schalter „Eigene Bilder zeichnen“
        g["draw_things"] = st["draw_things"]
    return {"global": g} if g else {}


# ---------------------------------------------------------------- kleine Helfer
def _quiet(cmd, timeout=15, **kw):
    """-> (Rückgabewert, Ausgabe). Nie ein Fehler."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           stdin=subprocess.DEVNULL, **kw)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return -1, str(e)


def _free_gb(path):
    path = os.path.abspath(path)
    while not os.path.isdir(path) and os.path.dirname(path) != path:
        path = os.path.dirname(path)
    return shutil.disk_usage(path).free / 1e9


def _short(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path == home or path.startswith(home + os.sep) else path


def videos_dir():
    """Ordner für fertige Videos beim Windows-Setup: „Videos\\AI Clips“, auch wenn der Ordner verschoben wurde (OneDrive)."""
    d = os.path.join(os.path.expanduser("~"), "Videos")
    if NT:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                d = os.path.expandvars(winreg.QueryValueEx(k, "My Video")[0]) or d
        except OSError:
            pass
    return os.path.join(d, "AI Clips")


def _node_dir(base):
    return os.path.join(base, ".tools", "node") if NT else os.path.join(base, ".tools", "node", "bin")


def _env(base):
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join(p for p in (_node_dir(base), env.get("RVF_NODE_PATH"), env.get("PATH")) if p)
    return env


def _which(base, name):
    return shutil.which(name, path=_env(base)["PATH"])


def _uv():
    exe = "uv.exe" if NT else "uv"
    home = os.path.expanduser("~")
    for p in (shutil.which("uv"), os.path.join(home, ".local", "bin", exe), os.path.join(home, ".cargo", "bin", exe),
              os.path.join(os.path.dirname(sys.executable), exe)):
        if p and os.path.isfile(p):
            return p
    return None


def _sudo():
    """Vorsatz für Systempakete, wenn das ohne Passwort geht (root oder Distrobox), sonst None."""
    if NT or not shutil.which("apt-get"):
        return None
    if os.geteuid() == 0:
        return []
    return ["sudo", "-n"] if shutil.which("sudo") and _quiet(["sudo", "-n", "true"], 5)[0] == 0 else None


# ---------------------------------------------------------------- einzelne Prüfungen
WHY = {"python": "Das Grundgerüst des Programms.", "node": "Führt den Renderer aus, der die Videos zeichnet.",
       "renderer": "Zeichnet Figuren, Untertitel und Szenen.", "browser": "Macht aus den Szenen die einzelnen Bilder des Videos.",
       "voices": "Liest englische Storys vor.", "languages": "Liest Storys in anderen Sprachen vor. Jede Sprache ist einzeln wählbar.",
       "window": "AI Clips läuft damit in einem eigenen Fenster statt im Browser.",
       "llm": "Schreibt Storys, erzählt Texte neu und plant Szenen, lokal und kostenlos.",
       "comfy": "Erzeugt Bilder und kurze Clips mit KI-Modellen. AI Clips zeichnet damit Dinge, für die es keine fertige Zeichnung gibt.",
       "ffmpeg": "Nur für Befehle über die Kommandozeile."}


def _item(id, name, state, text, need=True, actions=(), detail="", why=""):
    """Ein Teil der Einrichtung. state: ok | warn | bad (bad nur, wenn ohne das Teil gar nichts geht)."""
    return {"id": id, "name": name, "state": state, "text": text, "need": need, "detail": detail,
            "why": why or WHY.get(id, ""), "actions": list(actions)}


def _action(id, label, what, download=0, disk=0, target="", license="", url="", auto=True, note="", missing=True, needs=()):
    """download/disk in MB. auto = vorausgewählt. needs = ids anderer Aktionen, die vorher nötig sind."""
    return {"id": id, "label": label, "what": what, "download_mb": round(download), "disk_mb": round(disk or download),
            "target": _short(target), "license": license, "license_url": url, "auto": auto, "note": note,
            "missing": missing, "needs": list(needs)}


def _missing_packages(base):
    out = []
    try:
        with open(os.path.join(base, "requirements.txt"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return ["requirements.txt"]
    for line in lines:
        line = line.split("#")[0].strip()
        m = re.match(r"[A-Za-z0-9._-]+", line)
        if not m:
            continue
        if ";" in line:   # nur für ein bestimmtes System gedacht
            try:
                from packaging.markers import Marker
                if not Marker(line.split(";", 1)[1].strip()).evaluate():
                    continue
            except Exception:
                continue
        try:
            importlib.metadata.version(m.group(0))
        except importlib.metadata.PackageNotFoundError:
            out.append(m.group(0))
    return out


def check_python(base):
    act = _action("python", "Reparieren", "Python-Pakete von AI Clips nachinstallieren", 160, 500,
                  sys.prefix, "freie Lizenzen, u. a. MIT, BSD, Apache 2.0; Piper: GPL 3.0",
                  "https://pypi.org/project/piper-tts/")
    miss = _missing_packages(base)
    if miss:
        return _item("python", "Python-Pakete", "bad", "Es fehlt: " + ", ".join(miss) + ".", actions=[act])
    return _item("python", "Python-Pakete", "ok", f"Vollständig (Python {platform.python_version()}).",
                 actions=[{**act, "missing": False}])


def check_node(base):
    act = _action("node", "Installieren", "Node.js 22 in den Programmordner laden", 35, 200,
                  os.path.join(base, ".tools", "node"), "MIT", "https://github.com/nodejs/node/blob/main/LICENSE")
    node = _which(base, "node")
    if not node:
        return _item("node", "Node.js", "bad", "Fehlt. Damit werden die Videos gezeichnet.", actions=[act])
    code, out = _quiet([node, "-v"])
    m = re.match(r"v(\d+)", out)
    if code or not m:
        return _item("node", "Node.js", "bad", "Ist da, startet aber nicht.", detail=out[-500:],
                     actions=[{**act, "label": "Reparieren"}])
    if int(m.group(1)) < NODE_MIN:
        return _item("node", "Node.js", "bad", f"{out} ist zu alt, nötig ist mindestens Version {NODE_MIN}.",
                     actions=[act])
    if not _which(base, "npm"):
        return _item("node", "Node.js", "bad", f"{out} ist da, aber der Paketdienst npm fehlt.", actions=[act])
    return _item("node", "Node.js", "ok", f"Bereit ({out}).", actions=[{**act, "label": "Neu laden", "missing": False}])


def _npm_state(base):
    """-> "" wenn alles passt, sonst was nicht stimmt."""
    nm = os.path.join(base, "cartoon", "node_modules")
    if not os.path.isdir(os.path.join(nm, "@remotion", "renderer")):
        return "Fehlt."
    try:
        with open(os.path.join(base, "cartoon", "package-lock.json"), encoding="utf-8") as f:
            want = json.load(f)["packages"]
        with open(os.path.join(nm, ".package-lock.json"), encoding="utf-8") as f:
            have = json.load(f)["packages"]
    except (OSError, ValueError, KeyError):
        return "Wurde nicht fertig installiert."
    for path, p in want.items():
        if not path or p.get("optional") or p.get("peer") and path not in have:
            continue
        if path not in have or not os.path.isdir(os.path.join(base, "cartoon", *path.split("/"))):
            return f"Unvollständig, es fehlt zum Beispiel {path.removeprefix('node_modules/')}."
        if have[path].get("version") != p.get("version"):
            return "Passt nicht zur Programmversion."
    return ""


def check_renderer(base):
    act = _action("renderer", "Installieren", "2D-Comic-Renderer (Remotion) laden", 200, 650,
                  os.path.join(base, "cartoon", "node_modules"),
                  "Remotion: kostenlos für Einzelpersonen und Firmen bis 3 Leute, auch für Videos, die Geld verdienen",
                  "https://www.remotion.dev/docs/license")
    bad = _npm_state(base)
    if bad:
        return _item("renderer", "2D-Comic-Renderer", "bad", bad,
                     actions=[{**act, "label": "Installieren" if bad == "Fehlt." else "Reparieren"}])
    return _item("renderer", "2D-Comic-Renderer", "ok", "Vollständig (Remotion).",
                 actions=[{**act, "label": "Reparieren", "missing": False}])


def find_browser(base):
    env = os.environ.get("REMOTION_CHROME")
    if env and os.path.isfile(env):
        return env
    pat = os.path.join(base, "cartoon", "node_modules", ".remotion", "**",
                       "chrome-headless-shell" + (".exe" if NT else ""))
    hits = [p for p in glob.glob(pat, recursive=True) if os.path.isfile(p)]
    # render.mjs nimmt sonst ein installiertes Google Chrome
    return hits[0] if hits else next((p for p in ("/usr/bin/google-chrome",) if os.path.isfile(p)), None)


def check_browser(base):
    act = _action("browser", "Installieren", "Render-Browser (Chrome Headless Shell) laden", 110, 260,
                  os.path.join(base, "cartoon", "node_modules", ".remotion"), "Chromium: BSD und weitere freie Lizenzen",
                  "https://chromium.googlesource.com/chromium/src/+/main/LICENSE")
    exe = find_browser(base)
    if not exe:
        return _item("browser", "Render-Browser", "bad", "Fehlt. Er zeichnet die Bilder der Videos.", actions=[act])
    fix = {**act, "label": "Reparieren"}
    if NT:   # unter Windows liefert --version keine Ausgabe, dort zeigt erst der Probelauf, ob er startet
        return _item("browser", "Render-Browser", "ok", "Vorhanden.", actions=[{**fix, "missing": False}])
    code, out = _quiet([exe, "--version"], 20)
    if code == 0:
        return _item("browser", "Render-Browser", "ok", f"Startet ({out.splitlines()[-1][:60] if out else 'ok'}).",
                     actions=[{**fix, "missing": False}])
    libs = sorted(set(re.findall(r"(\S+) => not found", _quiet(["ldd", exe])[1])))
    if not libs:
        return _item("browser", "Render-Browser", "bad", "Ist da, startet aber nicht.", detail=out[-800:], actions=[fix])
    if _sudo() is not None:
        a = _action("syslibs", "Reparieren", "Fehlende System-Bibliotheken für den Render-Browser", 30, 120,
                    "System (apt)", "freie Lizenzen der Linux-Pakete", "https://www.remotion.dev/docs/miscellaneous/linux-dependencies")
        return _item("browser", "Render-Browser", "bad", "Startet nicht, weil System-Bibliotheken fehlen.",
                     detail="Fehlt: " + ", ".join(libs), actions=[a])
    cmd = "sudo apt install " + " ".join(BROWSER_LIBS) if shutil.which("apt-get") else \
        "sudo dnf install nss atk at-spi2-atk cups-libs mesa-libgbm alsa-lib libXrandr libxkbcommon libXcomposite " \
        "libXdamage pango cairo"
    return _item("browser", "Render-Browser", "bad",
                 "Startet nicht, weil System-Bibliotheken fehlen. Das braucht dein Passwort. Bitte im Terminal ausführen: "
                 + cmd, detail="Fehlt: " + ", ".join(libs))


def check_ffmpeg(base):
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return _item("ffmpeg", "ffmpeg", "ok", "Vorhanden.", need=False)
    text = "Fehlt. Für den 2D-Comic nicht nötig, nur für Standbilder über die Kommandozeile."
    lic = ("LGPL/GPL (nur das Programm, nicht deine Videos)", "https://ffmpeg.org/legal.html")
    acts = []
    if NT and shutil.which("winget"):
        acts = [_action("ffmpeg", "Installieren", "ffmpeg über winget", 100, 300, "System (winget)", *lic, auto=False)]
    elif _sudo() is not None:
        acts = [_action("ffmpeg", "Installieren", "ffmpeg über apt", 60, 250, "System (apt)", *lic, auto=False)]
    return _item("ffmpeg", "ffmpeg", "warn", text, need=False, actions=acts)


def check_voices(base, cfg):
    d = cfg["global"]["models_dir"]
    bad = [f for f, (size, _) in KOKORO.items()
           if not os.path.isfile(os.path.join(d, f)) or os.path.getsize(os.path.join(d, f)) != size]
    act = _action("voices", "Installieren", "Englische Stimmen (Kokoro) laden",
                  sum(KOKORO[f][0] for f in bad or KOKORO) / 1e6, 0, d, "Apache 2.0", f"{HF}/hexgrad/Kokoro-82M")
    if not bad:
        return _item("voices", "Englische Stimmen", "ok", "Vollständig (Kokoro).")
    broken = any(os.path.exists(os.path.join(d, f)) for f in bad)
    return _item("voices", "Englische Stimmen", "bad",
                 "Datei beschädigt oder nicht fertig geladen." if broken else "Fehlen. Ohne sie gibt es keinen Ton.",
                 actions=[{**act, "label": "Reparieren" if broken else "Installieren"}])


def _voice_action(d, pkg):
    p = lang.PACKAGES[pkg]
    return _action("voice:" + pkg, "Laden", p["name"], p["mb"], 13000 if pkg == "qwen" else 0, d, p["license"], p["url"],
                   auto=pkg == "de_DE-thorsten-medium", missing=not lang.installed(d, pkg))


def check_languages(base, cfg):
    """Stimmen für alle Sprachen außer Englisch, jedes Paket einzeln. Vorausgewählt ist nur Deutsch (Thorsten)."""
    d, name = cfg["global"]["models_dir"], "Stimmen für weitere Sprachen"
    have = [n for code, n in lang.LANGS.items() if code != "en" and any(lang.installed(d, p) for p in lang.packages_for(code))]
    acts = [_voice_action(d, p) for p in lang.PACKAGES if p != "kokoro"]
    if not have:
        return _item("languages", name, "warn", "Es ist nur Englisch da. Für Deutsch reicht Thorsten, Supertonic bringt 31 "
                     "Sprachen in einem Paket.", need=False, actions=acts)
    text = f"Vorhanden für {len(have)} Sprachen." if len(have) > 4 else "Vorhanden: " + ", ".join(have) + "."
    return _item("languages", name, "ok" if "Deutsch" in have else "warn", text, need=False, actions=acts)


def check_window(base):
    name, text = "Eigenes Programmfenster", "Fehlt noch etwas. AI Clips öffnet sich so lange im Browser."
    py = sys.executable if NT else "/usr/bin/python3"     # wie in start.ps1 und start.sh
    if _quiet([py, "desktop.py", "--check"], 30, cwd=base)[0] == 0:
        return _item("window", name, "ok", "Bereit.", need=False)
    if NT:
        return _item("window", name, "warn", text + " Unter Windows hilft „Reparieren“ bei den Python-Paketen.", need=False)
    if _sudo() is None:
        return _item("window", name, "warn", text + " Das braucht dein Passwort. Bitte im Terminal ausführen: bash "
                     + _short(os.path.join(base, "scripts", "setup-window.sh")), need=False)
    return _item("window", name, "warn", text, need=False, actions=[
        _action("window", "Installieren", "Pakete für das Programmfenster (GTK, WebKit)", 150, 500, "System (apt)",
                "LGPL und weitere freie Lizenzen", "https://webkitgtk.org/")])


def check_llm():
    try:
        s = llm.status()
        ok, text = s["state"] in ("ready", "standby"), s["message"]
    except Exception as e:
        ok, text = False, f"Zustand unbekannt ({e})."
    return _item("llm", "Lokales Sprachmodell", "ok" if ok else "warn", text, need=False)


# ---------------------------------------------------------------- ComfyUI
def comfy_code(d):
    """Ordner mit main.py: direkt oder eine Ebene tiefer (Windows-Portable)."""
    for p in (d, os.path.join(d, "ComfyUI")):
        if os.path.isfile(os.path.join(p, "main.py")) and os.path.isdir(os.path.join(p, "custom_nodes")):
            return p
    return None


def _comfy_python(d):
    """Python, mit dem ein vorhandenes ComfyUI läuft."""
    sub = ("Scripts", "python.exe") if NT else ("bin", "python")
    code = comfy_code(d) or d
    for p in [os.path.join(d, "python_embeded", "python.exe")] + \
             [os.path.join(r, v, *sub) for r in (code, d) for v in ("venv", ".venv", "env")]:
        if os.path.isfile(p):
            return p
    return None


def _start_file(d):
    for f in (("run_nvidia_gpu.bat", "run_amd_gpu.bat", "start.bat") if NT else ("start.sh", "run.sh")):
        if os.path.isfile(os.path.join(d, f)):
            return f
    return None


def find_comfy(cfg):
    """Andere ComfyUI-Ordner auf dem Rechner (nur übliche Orte, keine Suche über die ganze Platte)."""
    home = os.path.expanduser("~")
    roots = [home, os.path.join(home, "Documents"), os.path.join(home, "Downloads"), os.path.join(home, "ai"),
             os.path.join(home, "AI"), os.path.join(home, "apps")]
    if NT:
        roots += [f"{c}:\\" for c in "CDEFG"] + [f"{c}:\\AI" for c in "CDEFG"]
    else:
        roots += ["/opt"]
    cur, out = os.path.realpath(comfy.settings(cfg)["dir"]), []
    for r in roots:
        for n in ("ComfyUI", "comfyui", "ComfyUI_windows_portable"):
            d = os.path.realpath(os.path.join(r, n))
            if d != cur and d not in out and comfy_code(d) and not os.path.exists(os.path.join(d, MARKER)):
                out.append(d)
    return out


def _marker(d):
    try:
        with open(os.path.join(d, MARKER), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _nodes_state(base, code):
    link = os.path.join(code, "custom_nodes", "ai_clips")
    if not os.path.lexists(link):
        return "missing"
    if os.path.realpath(link) == os.path.realpath(os.path.join(base, "comfyui_nodes")):
        return "ok"
    # Nur ein Verweis (kein echter Ordner) darf ersetzt werden
    return "old" if os.path.islink(link) or (NT and os.path.isjunction(link)) else "foreign"


def check_comfy(base, cfg):
    s = comfy.settings(cfg)
    d, up = s["dir"], comfy.running(s["url"])
    opt = "Freiwillig, der 2D-Comic braucht es nicht."
    lic = ("GPL 3.0 (nur das Programm, nicht deine Bilder und Videos)",
           "https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE")
    code, m = comfy_code(d), _marker(d)
    install = _action("comfy", "Installieren", "ComfyUI mit PyTorch für Nvidia-Karten", 4100, 10000, d, *lic, auto=False,
                      note="Ohne KI-Modelle. Die sind extra.")
    models = _model_actions(code or d, new=True)
    if m and not m.get("done"):
        return _item("comfy", "ComfyUI", "warn", "Die Installation wurde nicht fertig. " + opt, need=False,
                     actions=[{**install, "label": "Fortsetzen"}, *models])
    if code and os.path.isfile(os.path.join(d, s["start"])):
        acts = []
        st = _nodes_state(base, code)
        text = f"Gefunden in {_short(d)}, wird mitbenutzt. " + ("Läuft gerade." if up else "Ist gerade aus.")
        if st in ("missing", "old"):
            text += " Die AI-Clips-Bausteine sind dort noch nicht eingetragen."
            acts = [_action("nodes", "Eintragen", "AI-Clips-Bausteine und Workflow in ComfyUI eintragen", 0, 0,
                            os.path.join(code, "custom_nodes", "ai_clips"), "Teil von AI Clips")]
        elif st == "foreign":
            text += " Dort liegt schon ein eigener Ordner „ai_clips“, den AI Clips nicht anfasst."
        return _item("comfy", "ComfyUI", "warn" if acts else "ok", text + " " + opt, need=False,
                     actions=acts + _model_actions(code))
    if up:
        return _item("comfy", "ComfyUI", "ok", f"Läuft unter {s['url']}. Der Ordner ist nicht bekannt, deshalb kann "
                     "AI Clips es nicht selbst starten.", need=False)
    acts = []
    for i, p in enumerate(([d] if code else []) + find_comfy(cfg)):
        if _start_file(p) or _comfy_python(p):
            acts.append(_action(f"comfy-use:{p}", "Dieses benutzen", f"Vorhandenes ComfyUI benutzen: {_short(p)}", 0, 0,
                                p, "bleibt unverändert", auto=i == 0))
    if acts:
        return _item("comfy", "ComfyUI", "warn", f"Es gibt schon ein ComfyUI in {acts[0]['target']}. " + opt, need=False,
                     actions=acts)
    if code or (os.path.isdir(d) and os.listdir(d)):
        return _item("comfy", "ComfyUI", "warn", f"In {_short(d)} liegt schon etwas, das AI Clips nicht starten kann. "
                     "Es bleibt unverändert. " + opt, need=False)
    g = comfy.gpu()
    if not g["ok"]:
        return _item("comfy", "ComfyUI", "warn", "Nicht installiert. Die automatische Installation braucht eine "
                     "Nvidia-Karte, die AI Clips sehen kann. " + opt, need=False)
    return _item("comfy", "ComfyUI", "warn", "Nicht installiert. " + opt, need=False, actions=[install, *models])


def _model_dirs(code, sub):
    """models/<sub> und Ordner aus extra_model_paths.yaml."""
    out = [os.path.join(code, "models", sub)]
    try:
        import yaml
        with open(os.path.join(code, "extra_model_paths.yaml"), encoding="utf-8") as f:
            for sec in (yaml.safe_load(f) or {}).values():
                for p in str((sec or {}).get(sub) or "").split("\n"):
                    if p.strip():
                        out.append(os.path.join(code, os.path.expanduser(sec.get("base_path") or ""), p.strip()))
    except (OSError, AttributeError, ValueError, ImportError):
        pass
    except Exception:   # kaputte YAML-Datei: dann nur der Standardordner
        pass
    return out


def _model_missing(code, m):
    out = []
    for sub, path, size, sha in m["files"]:
        name = os.path.basename(path)
        if not any(os.path.isfile(os.path.join(d, name)) for d in _model_dirs(code, sub)):
            out.append((sub, path, size, sha))
    return out


def _model_actions(code, new=False):
    """KI-Modelle als Unterpunkte von ComfyUI. new: ComfyUI kommt erst noch und wird dann mit ausgewählt."""
    out = []
    for k, m in MODELS.items():
        miss = _model_missing(code, m)
        out.append(_action("model:" + k, "Laden", m["name"], sum(f[2] for f in miss or m["files"]) / 1e6, 0,
                           os.path.join(code, "models"), m["license"] + " (auch für veröffentlichte Videos)", m["url"],
                           auto=False, missing=bool(miss), needs=["comfy"] if new else ()))
    return out


# ---------------------------------------------------------------- Rechner
def check_gpu():
    g = comfy.gpu()
    if g["ok"]:
        return _item("gpu", "Grafikkarte", "ok", f"Nvidia-Karte mit {g['total_gb']} GB, davon {g['free_gb']} GB frei.",
                     need=False)
    text = "Keine Nvidia-Karte gefunden."
    if os.path.exists("/proc/driver/nvidia/version"):
        text = "Eine Nvidia-Karte ist da, aber AI Clips kann sie nicht abfragen (nvidia-smi fehlt in dieser Umgebung)."
    elif not NT:
        vendors = set()
        for f in glob.glob("/sys/class/drm/card*/device/vendor"):
            try:
                with open(f) as fh:
                    vendors.add(fh.read().strip())
            except OSError:
                pass
        if vendors & {"0x1002", "0x8086"}:
            text = "AMD- oder Intel-Grafik gefunden."
    return _item("gpu", "Grafikkarte", "warn", text + " Der 2D-Comic rendert auch ohne. Nur ComfyUI und ein schnelles "
                 "lokales Sprachmodell brauchen sie.", need=False)


def check_disk(base, cfg):
    gb = min(_free_gb(base), _free_gb(cfg["global"]["output_dir"]))
    state = "bad" if gb < 3 else "warn" if gb < 15 else "ok"
    text = f"{gb:.0f} GB frei." + {"bad": " Zu wenig zum Rendern. Bitte Platz schaffen.",
                                   "warn": " Das reicht für einige Videos, wird aber knapp.", "ok": ""}[state]
    return _item("disk", "Speicherplatz", state, text)


def check_git(base):
    if updater.release(base):
        return _item("git", "Aktualisieren", "ok", "Der Aktualisieren-Knopf lädt neue Versionen von GitHub.", need=False)
    if not shutil.which("git"):
        return _item("git", "Aktualisieren", "warn", "Git fehlt, deshalb geht der Aktualisieren-Knopf nicht.", need=False)
    if not os.path.exists(os.path.join(base, ".git")):
        return _item("git", "Aktualisieren", "warn", "AI Clips wurde als ZIP geladen. Für den Aktualisieren-Knopf bitte "
                     "einmal mit „git clone“ installieren.", need=False)
    return _item("git", "Aktualisieren", "ok", "Der Aktualisieren-Knopf kann neue Versionen holen.", need=False)


def check(base, cfg):
    """Alle Prüfungen. Dauert höchstens ein paar Sekunden und verändert nichts."""
    jobs = [lambda: check_python(base), lambda: check_node(base), lambda: check_renderer(base),
            lambda: check_browser(base), lambda: check_voices(base, cfg), lambda: check_disk(base, cfg),
            lambda: check_languages(base, cfg), lambda: check_window(base), check_llm, check_gpu, lambda: check_comfy(base, cfg),
            lambda: check_ffmpeg(base), lambda: check_git(base)]
    own = [lambda m=m: m.check(base, cfg) for m in _parts()]
    from concurrent.futures import ThreadPoolExecutor
    items = []
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(_safe_check, jobs + own):
            for i in r if isinstance(r, list) else [r]:
                at = next((n for n, x in enumerate(items) if x["id"] == i["id"] != "error"), None)
                if at is None:
                    items.append(i)
                else:
                    items[at] = i
    st = load_state()
    bad = sum(i["state"] == "bad" for i in items)
    return {"items": items, "ready": not bad, "bad": bad, "seen": bool(st.get("seen")), "release": bool(updater.release(base)), "test": st.get("test"),
            "free_gb": round(_free_gb(base), 1), "todo": st.get("todo") or [], "task": TASK.view() if TASK else None}


def _safe_check(fn):
    try:
        return fn()
    except Exception as e:   # eine kaputte Prüfung darf die Übersicht nicht verhindern
        return _item("error", "Prüfung", "warn", f"Eine Prüfung ist fehlgeschlagen: {e}", need=False)


# ---------------------------------------------------------------- Ausführen
class Task:
    def __init__(self, ids):
        self.ids, self.status, self.label = ids, "läuft", "Starte"
        self.step, self.pct, self.log, self.error, self.stop, self.proc = 0, None, [], "", False, None
        self.states = {i: "wartet" for i in ids}      # je Teil: wartet | läuft | fertig | Fehler
        self.weights = {i: 20 for i in ids}           # Anteil am Gesamtfortschritt, etwa die Größe in MB

    def say(self, msg):
        self.log = (self.log + [str(msg)])[-400:]

    def alive(self):
        if self.stop:
            raise Cancelled()

    def total(self):
        done = sum(w * ({"wartet": 0, "läuft": (self.pct or 0) / 100}.get(self.states[i], 1)) for i, w in self.weights.items())
        return round(100 * done / sum(self.weights.values()), 1)

    def view(self):
        return {"ids": self.ids, "states": self.states, "total_pct": self.total(), "base_ready": not blocks_render(), "status": self.status, "label": self.label, "step": self.step, "steps": len(self.ids), "pct": self.pct,
                "error": self.error, "log": "\n".join(self.log[-150:])}


TASK, _LOCK = None, threading.Lock()


# Ohne diese Schritte entsteht kein Video. Solange sie laufen oder warten, wird nicht gerendert.
BASE_STEPS = ("update", "python", "node", "renderer", "browser", "syslibs", "voices")


def busy():
    return bool(TASK and TASK.status == "läuft")


def blocks_render():
    return busy() and any(s in ("wartet", "läuft") and i in BASE_STEPS for i, s in TASK.states.items())


def _kill(p):
    try:
        if NT:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGTERM)
        p.wait(timeout=10)
    except Exception:
        try:
            p.kill()
        except OSError:
            pass


def _run(task, cmd, cwd=None, env=None):
    """Befehl mit Protokoll, Abbrechen und verständlichem Fehler."""
    task.alive()
    task.say("$ " + " ".join(str(c) for c in cmd))
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW} if NT else \
        {"start_new_session": True}
    try:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", **kw)
    except OSError as e:
        raise SetupError(f"{os.path.basename(str(cmd[0]))} lässt sich nicht starten: {e}") from e
    task.proc = p
    tail = []
    try:
        if task.stop:       # Abbrechen kam genau zwischen Start und Merken
            _kill(p)
        for line in p.stdout:
            line = line.rstrip()
            if line:
                task.say(line[-300:])
                tail = (tail + [line])[-6:]
        p.wait()
    finally:
        task.proc = None
        p.stdout.close()
    task.alive()
    if p.returncode:
        text = "\n".join(tail)
        hint = "Kein Speicherplatz mehr frei. " if re.search("ENOSPC|No space left", text) else \
            "Keine Verbindung ins Internet. " if re.search("ENOTFOUND|EAI_AGAIN|resolve host|dns error|internet connection", text) else ""
        raise SetupError(f"{hint}{os.path.basename(str(cmd[0]))} ist fehlgeschlagen: {text[-600:]}")


def _open(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "ai-clips-setup", **(headers or {})})
    return urllib.request.urlopen(req, timeout=60)


def _download(task, url, dest, size=None, sha=None, done=0, total=0):
    """Lädt nach <Ziel>.part, setzt abgebrochene Downloads fort, prüft Größe und Prüfsumme, benennt erst dann um."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if have and (not sha or (size and have > size)):   # ohne Prüfsumme lieber neu anfangen
        os.remove(part)
        have = 0
    task.say(f"Lade {url}")
    if not (size and have == size):
        try:
            with _open(url, {"Range": f"bytes={have}-"} if have else None) as r:
                if have and r.status != 206:
                    have = 0
                length = have + int(r.headers.get("Content-Length") or 0)
                with open(part, "ab" if have else "wb") as f:
                    while True:
                        task.alive()
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        f.write(chunk)
                        have += len(chunk)
                        task.pct = min(100, round(100 * (done + have) / (total or size or length or have), 1))
        except urllib.error.HTTPError as e:
            raise SetupError(f"Download abgelehnt (Fehler {e.code}): {url}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise SetupError(f"Download abgebrochen, bitte noch einmal versuchen ({getattr(e, 'reason', e)}).") from e
        except OSError as e:
            if e.errno == 28:
                raise SetupError("Kein Speicherplatz mehr frei.") from e
            raise
        if length and have < length:
            raise SetupError("Download unvollständig. Beim nächsten Versuch geht es an dieser Stelle weiter.")
    if sha:
        task.say("Prüfe die Datei …")
        h = hashlib.sha256()
        with open(part, "rb") as f:
            while chunk := f.read(1 << 22):
                task.alive()
                h.update(chunk)
        if h.hexdigest() != sha:
            os.remove(part)
            raise SetupError(f"{os.path.basename(dest)} ist beschädigt angekommen. Bitte noch einmal versuchen.")
    os.replace(part, dest)
    return have


def _save_env(base):
    """Wie install.sh: Umgebung für Startskript und ComfyUI-Bausteine, gilt sofort auch für dieses Programm."""
    chrome = find_browser(base) or ""
    os.makedirs(os.path.join(base, ".tools"), exist_ok=True)
    with open(os.path.join(base, ".tools", "env.json"), "w", encoding="utf-8") as f:
        json.dump({"path": _node_dir(base), "CHROME_PATH": chrome, "REMOTION_CHROME": chrome}, f)
    os.environ["PATH"] = _env(base)["PATH"] if _node_dir(base) not in os.environ.get("PATH", "") else os.environ["PATH"]
    if chrome:
        os.environ["CHROME_PATH"] = os.environ["REMOTION_CHROME"] = chrome


def _get_uv(task):
    uv = _uv()
    if not uv:     # offizielles Paket von PyPI in die eigene Python-Umgebung
        _run(task, [sys.executable, "-m", "ensurepip", "--upgrade"])
        _run(task, [sys.executable, "-m", "pip", "install", "uv"])
        uv = _uv()
    if not uv:
        raise SetupError("Das Werkzeug „uv“ fehlt. Bitte install.sh (Linux) oder install.bat (Windows) noch einmal starten.")
    return uv


def do_python(task, base, cfg):
    _run(task, [_get_uv(task), "pip", "install", "--python", sys.executable, "-r", "requirements.txt"], base)
    importlib.invalidate_caches()


def do_node(task, base, cfg):
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    suffix = f"win-{arch}.zip" if NT else f"linux-{arch}.tar.xz"
    try:
        with _open("https://nodejs.org/dist/latest-v22.x/SHASUMS256.txt") as r:
            sums = r.read().decode()
    except OSError as e:
        raise SetupError(f"nodejs.org ist nicht erreichbar ({getattr(e, 'reason', e)}).") from e
    m = re.search(rf"^([0-9a-f]{{64}})\s+(node-v[\d.]+-{re.escape(suffix)})$", sums, re.M)
    if not m:
        raise SetupError("Für dieses System gibt es kein fertiges Node.js.")
    tools = os.path.join(base, ".tools")
    pack, tmp, dest = os.path.join(tools, m.group(2)), os.path.join(tools, "node.neu"), os.path.join(tools, "node")
    _download(task, "https://nodejs.org/dist/latest-v22.x/" + m.group(2), pack, sha=m.group(1))
    shutil.rmtree(tmp, ignore_errors=True)
    if NT:
        with zipfile.ZipFile(pack) as z:
            z.extractall(tmp)
    else:
        with tarfile.open(pack) as t:
            t.extractall(tmp, filter="tar")
    os.remove(pack)
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(os.path.join(tmp, os.listdir(tmp)[0]), dest)
    shutil.rmtree(tmp, ignore_errors=True)
    _save_env(base)


def _npm(task, base, *args):
    npm = _which(base, "npm")
    if not npm:
        raise SetupError("Zuerst wird Node.js gebraucht.")
    _run(task, [npm, *args], os.path.join(base, "cartoon"), _env(base))


def do_renderer(task, base, cfg):
    # --no-save: package-lock.json bleibt unverändert, sonst stolpert der Aktualisieren-Knopf darüber
    _npm(task, base, "install", "--no-save", "--no-audit", "--no-fund")
    if _npm_state(base):    # halbe Ordner von einem Abbruch: sauber neu, der Render-Browser bleibt dabei liegen
        nm = os.path.join(base, "cartoon", "node_modules")
        for n in os.listdir(nm):
            if n != ".remotion":
                p = os.path.join(nm, n)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
        _npm(task, base, "install", "--no-save", "--no-audit", "--no-fund")
    _save_env(base)


def do_browser(task, base, cfg):
    if _npm_state(base):
        raise SetupError("Zuerst wird der 2D-Comic-Renderer gebraucht.")
    # Ein kaputter Browser im Programmordner wird ersetzt; ein eigener an anderer Stelle bleibt unberührt.
    shutil.rmtree(os.path.join(base, "cartoon", "node_modules", ".remotion"), ignore_errors=True)
    os.environ.pop("REMOTION_CHROME", None)
    node = _which(base, "node")
    cli = os.path.join(base, "cartoon", "node_modules", "@remotion", "cli", "remotion-cli.js")
    _run(task, [node, cli, "browser", "ensure"], os.path.join(base, "cartoon"), _env(base))
    _save_env(base)


def _apt(task, names):
    pre = _sudo()
    if pre is None:
        raise SetupError("Systempakete brauchen hier dein Passwort. Bitte im Terminal: sudo apt install " + " ".join(names))
    env = [*pre, "env", "DEBIAN_FRONTEND=noninteractive"]
    _run(task, [*env, "apt-get", "update"])
    real = []
    for n in names:     # neuere Ubuntu-Versionen hängen t64 an manche Namen an
        cand = _quiet(["apt-cache", "policy", n], env={**os.environ, "LC_ALL": "C"})[1]
        real.append(n if re.search(r"Candidate: (?!\(none\))", cand) else n + "t64")
    _run(task, [*env, "apt-get", "install", "-y", "--no-install-recommends", *real])


def do_syslibs(task, base, cfg):
    _apt(task, BROWSER_LIBS)


def do_ffmpeg(task, base, cfg):
    if NT:
        _run(task, ["winget", "install", "--id", "Gyan.FFmpeg", "-e", "--silent", "--accept-package-agreements",
                    "--accept-source-agreements"])
    else:
        _apt(task, ["ffmpeg"])


def do_voices(task, base, cfg):
    d = cfg["global"]["models_dir"]
    todo = [f for f, (size, _) in KOKORO.items()
            if not os.path.isfile(os.path.join(d, f)) or os.path.getsize(os.path.join(d, f)) != size]
    total, done = sum(KOKORO[f][0] for f in todo), 0
    for f in todo:
        _download(task, KOKORO_URL + f, os.path.join(d, f), *KOKORO[f], done=done, total=total)
        done += KOKORO[f][0]


def do_voice(task, base, cfg, pkg):
    """Ein Stimmenpaket laden, siehe lang.PACKAGES."""
    d = cfg["global"]["models_dir"]
    if pkg not in lang.PACKAGES:
        raise SetupError("Dieses Stimmenpaket gibt es nicht.")
    if pkg == "kokoro":
        return do_voices(task, base, cfg)
    task.label = lang.PACKAGES[pkg]["name"]
    done, total = 0, lang.PACKAGES[pkg]["mb"] * 1e6
    for rel, url in tts.package_urls(pkg):
        dest = os.path.join(d, *rel.split("/"))
        if not os.path.isfile(dest):
            done += _download(task, url, dest, sha=tts.QWEN_SHA.get(rel), done=done, total=total)
    if pkg == "qwen":
        _qwen_env(task, d)


def _qwen_env(task, d):
    """Eigene Python-Umgebung mit PyTorch für die Qwen-Stimme. Die Merkdatei entsteht erst nach der Prüfung."""
    ready = os.path.join(d, *lang.QWEN_READY.split("/"))
    if os.path.isfile(ready):
        return
    uv, py, env = _get_uv(task), tts.qwen_python(d), os.path.join(d, "qwen-env")
    task.label, task.pct = "PyTorch für die Qwen-Stimme wird geladen", None
    if not os.path.isfile(py):
        _run(task, [uv, "venv", "--python", "3.12", env])
    _run(task, [uv, "pip", "install", "--python", py, "torch>=2.6,<2.17", "torchaudio", "--extra-index-url", TORCH_INDEX])
    _run(task, [uv, "pip", "install", "--python", py, "qwen-tts==0.1.1", "soundfile"])
    task.label = "Qwen-Stimme wird geprüft"
    _run(task, [py, "-c", "import torch, qwen_tts; print(torch.__version__, torch.cuda.is_available())"])
    with open(ready, "w", encoding="utf-8") as f:
        f.write("vollständig\n")


def do_window(task, base, cfg):
    _run(task, ["bash", os.path.join(base, "scripts", "setup-window.sh")], base)


# ---------------------------------------------------------------- ComfyUI einrichten
def _remember_comfy(cfg, d, start):
    save_state(comfy={"dir": d, "start": start})
    c = cfg["global"].setdefault("comfy", {})
    c.update(dir=d, start=start)


def _write_start(path, folder, python):
    """Eigenes Startskript für ein ComfyUI (Port und Adresse wie in AI Clips)."""
    if NT:
        text = f'@echo off\r\ncd /d "{folder}"\r\n"{python}" main.py --listen 127.0.0.1 --port 8188 %*\r\n'
    else:
        import shlex
        text = (f"#!/usr/bin/env bash\ncd {shlex.quote(folder)}\n"
                f'exec {shlex.quote(python)} main.py --listen 127.0.0.1 --port 8188 "$@"\n')
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    if not NT:
        os.chmod(path, 0o755)


def do_comfy_use(task, base, cfg, d):
    if d not in [os.path.realpath(comfy.settings(cfg)["dir"]), comfy.settings(cfg)["dir"], *find_comfy(cfg)]:
        raise SetupError("Dieser ComfyUI-Ordner wurde nicht gefunden.")
    start = _start_file(d)
    if not start:    # im fremden Ordner nichts anlegen: Startskript liegt bei AI Clips
        start = os.path.join(base, ".tools", "comfyui-start" + (".bat" if NT else ".sh"))
        os.makedirs(os.path.dirname(start), exist_ok=True)
        _write_start(start, comfy_code(d), _comfy_python(d))
    _remember_comfy(cfg, d, start)
    task.say(f"ComfyUI in {d} wird ab jetzt benutzt.")
    do_nodes(task, base, cfg)


def _comfy_git(task, d):
    git = ["git", "-C", d]
    code, out = _quiet(["git", "ls-remote", "--tags", COMFY_REPO], 60)
    tags = [tuple(map(int, t)) for t in re.findall(r"refs/tags/v(\d+)\.(\d+)\.(\d+)$", out, re.M)]
    if code or not tags:
        raise SetupError("GitHub ist nicht erreichbar, ComfyUI konnte nicht geladen werden.")
    tag = "v%d.%d.%d" % max(tags)
    task.label = f"ComfyUI {tag} wird geladen"
    if not os.path.isdir(os.path.join(d, ".git")):
        _run(task, [*git, "init", "-q"])
        _run(task, [*git, "remote", "add", "origin", COMFY_REPO])
    _run(task, [*git, "fetch", "--depth", "1", "origin", f"refs/tags/{tag}:refs/tags/{tag}"])
    _run(task, [*git, "checkout", "-q", "-f", tag])


def _comfy_zip(task, d):
    try:
        with _open("https://api.github.com/repos/Comfy-Org/ComfyUI/releases/latest") as r:
            tag = json.load(r)["tag_name"]
    except (OSError, ValueError, KeyError) as e:
        raise SetupError("GitHub ist nicht erreichbar, ComfyUI konnte nicht geladen werden.") from e
    task.label = f"ComfyUI {tag} wird geladen"
    pack, tmp = os.path.join(d, "comfyui.zip"), os.path.join(d, "comfyui.neu")
    _download(task, f"https://github.com/Comfy-Org/ComfyUI/archive/refs/tags/{tag}.zip", pack)
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(pack) as z:
        z.extractall(tmp)
    top = os.path.join(tmp, os.listdir(tmp)[0])
    for n in sorted(os.listdir(top), key=lambda n: n == "main.py"):     # main.py zuletzt: erst dann gilt es als vollständig
        dest = os.path.join(d, n)
        if os.path.isdir(dest):      # Rest eines abgebrochenen Versuchs
            shutil.rmtree(dest)
        os.replace(os.path.join(top, n), dest)
    shutil.rmtree(tmp, ignore_errors=True)
    os.remove(pack)


def do_comfy(task, base, cfg):
    d = os.path.abspath(comfy.settings(cfg)["dir"])
    m = _marker(d)
    if os.path.isdir(d) and os.listdir(d) and not m:
        raise SetupError(f"In {_short(d)} liegt schon etwas. AI Clips überschreibt nichts.")
    if not comfy.gpu()["ok"]:
        raise SetupError("Die automatische Installation braucht eine Nvidia-Karte.")
    uv = _get_uv(task)
    os.makedirs(d, exist_ok=True)

    def mark(**kw):
        with open(os.path.join(d, MARKER), "w", encoding="utf-8") as f:
            json.dump({"by": "AI Clips", "done": False, **kw}, f)

    mark()
    if not os.path.isfile(os.path.join(d, "main.py")):
        if shutil.which("git"):
            _comfy_git(task, d)
        else:       # Windows-Setup: ohne Git geht es mit dem ZIP derselben Version
            _comfy_zip(task, d)
    py = os.path.join(d, ".venv", *(("Scripts", "python.exe") if NT else ("bin", "python")))
    if not os.path.isfile(py):
        _run(task, [uv, "venv", "--python", "3.13", os.path.join(d, ".venv")], d)
    task.label = "PyTorch für ComfyUI wird geladen (dauert am längsten)"
    _run(task, [uv, "pip", "install", "--python", py, "torch", "torchvision", "torchaudio",
                "--extra-index-url", TORCH_INDEX], d)
    task.label = "Pakete für ComfyUI werden geladen"
    _run(task, [uv, "pip", "install", "--python", py, "-r", "requirements.txt"], d)
    task.label = "ComfyUI wird geprüft"
    _run(task, [py, "-c", "import torch; assert torch.cuda.is_available(), 'PyTorch sieht die Grafikkarte nicht. "
                          "Bitte den Nvidia-Treiber aktualisieren.'; print(torch.__version__, torch.cuda.get_device_name())"], d)
    start = "start.bat" if NT else "start.sh"
    if not os.path.exists(os.path.join(d, start)):
        _write_start(os.path.join(d, start), d, py)
    _remember_comfy(cfg, d, start)
    mark(done=True)
    do_nodes(task, base, cfg)


def do_nodes(task, base, cfg):
    code = comfy_code(comfy.settings(cfg)["dir"])
    if not code:
        raise SetupError("ComfyUI wurde nicht gefunden.")
    link, src = os.path.join(code, "custom_nodes", "ai_clips"), os.path.join(base, "comfyui_nodes")
    st = _nodes_state(base, code)
    if st == "foreign":
        raise SetupError("In ComfyUI liegt schon ein eigener Ordner „ai_clips“. AI Clips überschreibt ihn nicht.")
    if st == "old":
        os.rmdir(link) if NT else os.unlink(link)
    if st != "ok":
        if NT:
            _run(task, ["cmd", "/c", "mklink", "/J", link, src])
        else:
            os.symlink(src, link, target_is_directory=True)
    wf = os.path.join(code, "user", "default", "workflows", "AI Clips Story.json")
    if not os.path.exists(wf):     # ein vorhandener Workflow könnte angepasst sein
        os.makedirs(os.path.dirname(wf), exist_ok=True)
        shutil.copyfile(os.path.join(base, "workflows", "comfyui_story_workflow.json"), wf)
    task.say("AI-Clips-Bausteine sind eingetragen. Ein laufendes ComfyUI bitte neu starten.")


def do_model(task, base, cfg, key):
    m = MODELS.get(key)
    code = comfy_code(comfy.settings(cfg)["dir"])
    if not m or not code:
        raise SetupError("Zuerst wird ComfyUI gebraucht." if m else "Unbekanntes Modell.")
    todo = _model_missing(code, m)
    total, done = sum(f[2] for f in todo), 0
    for sub, path, size, sha in todo:
        _download(task, f"{HF}/{m['repo']}/resolve/{m['rev']}/{path}",
                  os.path.join(code, "models", sub, os.path.basename(path)), size, sha, done=done, total=total)
        done += size


def do_test(task, base, cfg):
    """Probelauf: ein Satz mit der Stimme und ein Bild mit dem Renderer. Kein Video, keine Grafikkarte."""
    try:
        task.label = "Probelauf: Stimme spricht einen Satz"
        d = cfg["global"]["models_dir"]
        code = ("import sys; from rvf import tts; a = tts.KokoroTTS(sys.argv[1]).synth('This is a test.', "
                "{'voice': 'am_michael'}); assert len(a) > tts.SR // 3; print('Stimme ok')")
        _run(task, [sys.executable, "-c", code, d], base, {**_env(base), "PYTHONPATH": base})
        task.label = "Probelauf: Renderer zeichnet ein Bild"
        cdir = os.path.join(base, "cartoon")
        out = os.path.join(base, "cache", "setup-test.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        node = _which(base, "node")
        if not node:
            raise SetupError("Node.js fehlt.")
        _run(task, [node, os.path.join(cdir, "node_modules", "@remotion", "cli", "remotion-cli.js"), "still",
                    "src/index.ts", "AutoStory", out, "--frame=30", "--scale=0.4", "--overwrite"], cdir, _env(base))
        save_state(test={"ok": True, "at": time.time()})
    except SetupError as e:
        save_state(test={"ok": False, "at": time.time(), "error": str(e)[:300]})
        raise


def do_update(task, base, cfg):
    """Nur beim Windows-Setup: neue Version laden, prüfen und ihr Setup starten."""
    new = updater.newer_releases(updater.release(base) or {})
    if not new:
        raise SetupError("Du hast schon die neueste Version.")
    new, dest = new[0], updater.setup_file(new[0])
    task.label = f"Version {new['version']} wird geladen"
    _download(task, new["url"], dest, new["size"], new["sha"])
    task.label = "Setup startet, AI Clips öffnet sich gleich neu"
    comfy.stop(cfg)
    updater.run_setup(dest)


STEPS = {"update": (do_update, "Aktualisieren"), "python": (do_python, "Python-Pakete"), "node": (do_node, "Node.js"),
         "renderer": (do_renderer, "2D-Comic-Renderer"), "browser": (do_browser, "Render-Browser"),
         "syslibs": (do_syslibs, "System-Bibliotheken"), "voices": (do_voices, "Englische Stimmen"),
         "voice": (do_voice, "Stimmen"), "window": (do_window, "Programmfenster"),
         "ffmpeg": (do_ffmpeg, "ffmpeg"),
         "comfy-use": (do_comfy_use, "Vorhandenes ComfyUI"), "comfy": (do_comfy, "ComfyUI"),
         "nodes": (do_nodes, "Bausteine für ComfyUI"), "model": (do_model, "KI-Modell"), "test": (do_test, "Probelauf")}


def _parts():
    """Angemeldete Module aus PARTS, die es in dieser Version gibt."""
    out = []
    for name in PARTS:
        full = f"{__package__}.{name}"
        if importlib.util.find_spec(full):
            out.append(importlib.import_module(full))
    return out


def steps():
    """Alle Schritte in der Reihenfolge, in der sie laufen: erst das Nötige, der Probelauf zuletzt."""
    out = dict(STEPS)
    for m in _parts():
        out.update(m.STEPS)
    out["test"] = out.pop("test")
    return out


def _needs_libs(base):
    b = check_browser(base)
    return b["state"] == "bad" and any(a["id"] == "syslibs" for a in b["actions"])


def _work(task, base, cfg):
    acts = {a["id"]: a for i in check(base, cfg)["items"] for a in i["actions"]}
    task.weights = {i: max(20, acts.get(i, {}).get("download_mb", 0)) for i in task.ids}
    table, failed = steps(), []
    try:
        for n, full in enumerate(task.ids, 1):
            sid, _, arg = full.partition(":")
            fn, name = table[sid]
            name = acts.get(full, {}).get("what") or name
            task.step, task.label, task.pct = n, name, None
            task.states[full] = "läuft"
            task.say(f"\n== {name}")
            try:
                task.alive()
                need = acts.get(full, {}).get("disk_mb", 0) / 1000
                where = comfy.settings(cfg)["dir"] if sid in ("comfy", "model") else base
                if need and _free_gb(where) < need + 1:
                    raise SetupError(f"Zu wenig Speicherplatz: {_free_gb(where):.0f} GB frei, nötig sind etwa {need + 1:.0f} GB.")
                fn(task, base, cfg, *([arg] if arg else []))
                if sid == "browser" and _needs_libs(base):   # Linux ohne passende Bibliotheken: gleich mit erledigen
                    task.label = "System-Bibliotheken für den Render-Browser"
                    do_syslibs(task, base, cfg)
                task.say("fertig")
                task.states[full] = "fertig"
                save_state(todo=[i for i in task.ids if task.states[i] != "fertig"])
            except SetupError as e:      # die übrigen Schritte trotzdem versuchen
                failed.append(f"{name}: {e}")
                task.say(f"FEHLER: {e}")
                task.states[full] = "Fehler"
        task.error = "\n".join(failed)
        task.status = "Fehler" if failed else "fertig"
    except Cancelled:
        task.status = "abgebrochen"
        task.say("Abgebrochen. Angefangene Downloads gehen beim nächsten Mal weiter.")
    except Exception as e:
        import traceback
        task.say(traceback.format_exc(limit=5))
        task.error, task.status = "\n".join(failed + [f"Interner Fehler: {e}"]), "Fehler"
    task.label, task.pct = "", None


def start(base, cfg, ids):
    global TASK
    ids = list(dict.fromkeys(str(i) for i in ids or []))
    order = list(steps())
    if not ids or any(i.partition(":")[0] not in order or
                      i.partition(":")[0] in STEPS and
                      (i.partition(":")[0] in ("comfy-use", "model", "voice")) != bool(i.partition(":")[2]) for i in ids):
        raise SetupError("Es wurde nichts zum Einrichten ausgewählt.")
    ids.sort(key=lambda i: (order.index(i.partition(":")[0]), ":" in i))     # „llm“ vor „llm:modell“
    with _LOCK:
        if busy():
            raise SetupError("Die Einrichtung läuft schon.")
        TASK = Task(ids)
    if ids != ["test"] and ids != ["update"]:
        save_state(todo=ids)      # nach Abbruch oder Neustart wieder vorausgewählt
    threading.Thread(target=_work, args=(TASK, base, cfg), daemon=True).start()
    return TASK.view()


def cancel():
    t = TASK
    if t and t.status == "läuft":
        t.stop = True
        if t.proc:
            _kill(t.proc)


def handle(action, data, base, cfg, rendering=False):
    if action == "check":
        return check(base, cfg)
    if action == "run":
        if rendering and any(str(i) in (*BASE_STEPS, "test") for i in data.get("ids") or []):
            raise SetupError("Es wird gerade ein Video gerendert. Bitte danach noch einmal versuchen.")
        return start(base, cfg, data.get("ids"))
    if action == "cancel":
        cancel()
    elif action == "seen":
        save_state(seen=True)
    elif action != "status":
        raise SetupError("Unbekannte Aktion.")
    return TASK.view() if TASK else {"status": ""}
