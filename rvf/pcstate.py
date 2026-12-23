"""Was der Planer (rvf/scheduler.py) vom Rechner wissen und einstellen muss:

- gate(): Ist die Grafikkarte frei? Spielmodus, Auslastung und freier Speicher. Fremde Programme werden nie beendet.
- keep_awake(): kein automatischer Ruhezustand, solange ein geplantes Video entsteht.
- set_wake(): den PC kurz vor dem nächsten Termin aus dem Ruhezustand holen (nur wenn eingeschaltet).
- autostart(): AI Clips nach der Anmeldung unsichtbar mitstarten (nur wenn eingeschaltet).
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import time

from . import comfy, llm

NT = os.name == "nt"
# Statusdatei der Spielwache „kopf-spielwache“: Datei da = Spielmodus an. Gibt es sie auf einem Rechner nicht, zählt sie nicht.
GAME_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "kopf", "spielmodus")
MODEL_GB = 9          # so viel braucht das Sprachmodell, wenn es noch nicht geladen ist
UNIT = "ai-clips-wecker"


# ---------------------------------------------------------------- Grafikkarte
def _num(x):
    return f"{x:.1f}".replace(".", ",")


def _who(users):
    top = [u for u in sorted(users, key=lambda u: -u["gb"]) if u["gb"] >= 0.5][:3]
    return " Belegt durch: " + ", ".join(f"{u['name']} ({_num(u['gb'])} GB)" for u in top) + "." if top else ""


def _model_loaded():
    s = llm.settings()
    try:
        return llm._has([m["name"] for m in llm._get(s["url"] + "/api/ps").get("models") or []], s["model"])
    except Exception:
        return False


def gate(settings, need_model=False):
    """-> {"ok", "text", "gpu"}: Darf jetzt ein Video beginnen, und wenn nein, warum nicht?"""
    if settings["game"] and os.path.exists(GAME_FILE):
        return {"ok": False, "text": "Der Spielmodus ist an.", "gpu": None}
    if not settings["gpu"]:
        return {"ok": True, "text": "Die Grafikkarte wird nicht geprüft, es zählt nur die Uhrzeit.", "gpu": None}
    if not comfy._smi():
        return {"ok": True, "text": "Die Grafikkarte lässt sich hier nicht prüfen (nur Nvidia). Es zählt nur die Uhrzeit.",
                "gpu": None}
    g = comfy.gpu()
    if not g["ok"]:
        return {"ok": False, "text": "Die Grafikkarte antwortet gerade nicht.", "gpu": g}
    util = g.get("util")
    if util is not None and util > settings["max_util"]:
        return {"ok": False, "text": f"Die Grafikkarte ist zu {util} % ausgelastet." + _who(g["users"]), "gpu": g}
    need = settings["min_free"]
    if need_model and llm.is_local() and MODEL_GB > need and not _model_loaded():
        need = MODEL_GB
    if g["free_gb"] < need:
        return {"ok": False, "text": f"Nur {_num(g['free_gb'])} GB Grafikspeicher frei, gebraucht werden {need:g} GB."
                + _who(g["users"]), "gpu": g}
    return {"ok": True, "gpu": g, "text": f"Grafikkarte frei: {_num(g['free_gb'])} GB"
            + ("" if util is None else f", {util} % ausgelastet") + "."}


# ---------------------------------------------------------------- Ruhezustand
def _host(cmd):
    """In einer Distrobox gehört der Dienst zum Rechner, nicht zur Box."""
    if os.path.exists("/run/.containerenv") and shutil.which("distrobox-host-exec"):
        return ["distrobox-host-exec", *cmd]
    return cmd


def _run(cmd):
    return subprocess.run(_host(cmd), capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL)


_AWAKE = {"until": 0}


def keep_awake():
    """Verhindert den automatischen Ruhezustand für ein paar Minuten. Während eines Renders regelmäßig aufrufen.
    Läuft immer von selbst aus, auch wenn AI Clips abstürzt. Von Hand geht der Ruhezustand weiterhin."""
    if NT:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x00000001)      # ES_SYSTEM_REQUIRED: Leerlauf-Uhr zurücksetzen
        return
    if time.time() < _AWAKE["until"] - 60:
        return
    _AWAKE["until"] = time.time() + 300
    try:
        subprocess.Popen(_host(["systemd-inhibit", "--what=idle", "--who=AI Clips", "--why=Geplantes Video wird gerendert",
                                "--mode=block", "sleep", "300"]), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass          # kein systemd: dann gelten die Energie-Einstellungen des Rechners


_WAKE = {"ts": None, "handle": None}


def set_wake(ts):
    """Weckt den PC zur Zeit ts (None = nicht wecken). -> Fehlertext oder "" """
    if ts == _WAKE["ts"]:
        return ""
    try:
        err = (_wake_windows if NT else _wake_linux)(ts)
    except Exception as e:
        err = str(e)
    _WAKE["ts"] = None if err else ts
    return f"Der PC lässt sich nicht wecken ({err.strip()[:160]})." if err else ""


def _wake_linux(ts):
    _run(["systemctl", "--user", "stop", UNIT + ".timer"])
    if ts is None:
        return ""
    when = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    r = _run(["systemd-run", "--user", f"--unit={UNIT}", "--collect", f"--on-calendar={when}",
              "--timer-property=WakeSystem=true", "--timer-property=AccuracySec=1s", "true"])
    if r.returncode:
        return r.stderr or "systemd-run"
    r = _run(["systemctl", "--user", "is-active", UNIT + ".timer"])
    return "" if r.stdout.strip() == "active" else "Der Wecker von systemd ist nicht aktiv"


def _wake_windows(ts):
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateWaitableTimerW.restype = ctypes.c_void_p
    if not _WAKE["handle"]:
        _WAKE["handle"] = k.CreateWaitableTimerW(None, True, None)
    h = ctypes.c_void_p(_WAKE["handle"])
    if ts is None:
        k.CancelWaitableTimer(h)
        return ""
    due = ctypes.c_longlong(int((ts + 11644473600) * 10_000_000))      # Sekunden seit 1970 -> FILETIME
    ctypes.set_last_error(0)
    ok = k.SetWaitableTimer(h, ctypes.byref(due), 0, None, None, True)
    if not ok:
        return f"Windows-Fehler {ctypes.get_last_error()}"
    return "Wecken wird von diesem PC nicht unterstützt" if ctypes.get_last_error() == 50 else ""


# ---------------------------------------------------------------- Mitstarten nach der Anmeldung
RUN_KEY, RUN_NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "AI Clips"


def _autostart_file():
    root = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(root, "autostart", "ai-clips-planer.desktop")


def _box():
    """Name der Distrobox, in der AI Clips läuft."""
    try:
        with open("/run/.containerenv", encoding="utf-8") as f:
            m = re.search(r'^name="?([\w.-]+)', f.read(), re.M)
            return m.group(1) if m else None
    except OSError:
        return None


def autostart():
    if NT:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                return bool(winreg.QueryValueEx(k, RUN_NAME)[0])
        except OSError:
            return False
    return os.path.exists(_autostart_file())


def set_autostart(base, on):
    if NT:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            if on:
                exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, f'"{exe}" "{os.path.join(base, "launch.py")}" --background')
            elif autostart():
                winreg.DeleteValue(k, RUN_NAME)
        return
    f = _autostart_file()
    if not on:
        if os.path.exists(f):
            os.remove(f)
        return
    start, box = os.path.join(base, "start.sh"), _box()
    quoted = '"' + re.sub(r'([\\"`$])', r"\\\1", start).replace("\\", "\\\\").replace("%", "%%") + '"'
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as fh:
        fh.write("[Desktop Entry]\nType=Application\nName=AI Clips (Planer)\nComment=Startet geplante Videos im Hintergrund\n"
                 f"Exec={f'distrobox enter {box} -- ' if box else ''}{quoted} --no-browser\nTerminal=false\nNoDisplay=true\n")
