"""Ollama bei Bedarf starten und danach wieder stoppen.

Der Dienst (ollama.service) gehört einem anderen Projekt. AI Clips startet und stoppt ihn nur; Dienstdatei, Autostart,
Modelle und Einstellungen bleiben unberührt. Regeln fürs Stoppen:
- nur, wenn AI Clips genau diesen Lauf gestartet hat (Vergleich über die InvocationID von systemd),
- nur nach einigen Minuten ohne Anfrage von AI Clips,
- nur, wenn niemand sonst ein Modell benutzt und keiner der Dienste läuft, die Ollama brauchen (NEIGHBOURS),
- immer über systemctl, nie über den Prozess (der Dienst hat Restart=always).
Beim Spielen (Spielmodus der Zentrale) startet nichts. Der Spielmodus stoppt Ollama selbst und startet es danach wieder;
AI Clips merkt sich dabei, dass der Lauf ursprünglich von ihm kam.
Läuft AI Clips in einer Distrobox, gehen die Befehle über distrobox-host-exec an das Hauptsystem.

Gibt es keinen Dienst, startet AI Clips das Programm selbst („ollama serve“): eine vorhandene Installation oder die eigene
aus .tools/ollama (rvf/setup_llm.py). Dann steht im Merker die Prozessnummer.
"""
import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import urllib.parse

UNIT = "ollama.service"
NEIGHBOURS = ("head-brain.service", "head-gasse.service", "open-webui.service")   # benutzen dasselbe Ollama
GAME_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "kopf", "spielmodus")   # vorhanden = Spielmodus an
GAME = "spielmodus"   # steht statt der InvocationID im Merker, solange ein Spiel unseren Lauf unterbricht
GAME_TEXT = ("Der Spielmodus ist an, deshalb bleibt das Sprachmodell aus. Beende das Spiel und klick dann noch einmal.")
MARKER = os.path.join(os.path.expanduser("~"), ".config", "ai-clips", "ollama_started")   # überlebt einen Neustart
IDLE = 900            # so viele Sekunden ohne Anfrage, dann wird gestoppt. Der Grafikspeicher ist schon vorher frei: vor dem
                      # Rendern und nach KEEP_ALIVE. Nach einem Neustart des Containers dauert die erste Antwort fast 2 Minuten
                      # (die Grafikkarten-Programme werden neu übersetzt), deshalb nicht nach jedem Video stoppen.
NEED_GB = 8           # freier Grafikspeicher für gemma4:12b
NEED_SMALL = {"gemma4:e4b-it-qat": 6, "gemma4:e4b": 6, "gemma4:e2b-it-qat": 4, "gemma4:e2b": 4}
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWN = os.path.join(BASE, ".tools", "ollama")      # von der Einrichtung angelegt
NT = os.name == "nt"
KEEP_ALIVE = 300      # so lange hält Ollama das Modell nach einer Anfrage von AI Clips (llm.py: "5m")

_LOCK = threading.RLock()
_S = {"ctl": None, "looked": 0.0, "last": 0.0, "watch": None}


def _run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout or p.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


def _ctl():
    """Befehl, mit dem sich der vorhandene Dienst steuern lässt, oder None. Erst Benutzerdienst, dann Systemdienst."""
    if _S["ctl"] or os.name == "nt" or time.time() - _S["looked"] < 60:
        return _S["ctl"]
    _S["looked"] = time.time()
    host = shutil.which("distrobox-host-exec") if os.path.exists("/run/.containerenv") else None
    base = [host, "systemctl"] if host else ["systemctl"] if shutil.which("systemctl") else None
    for cmd in ([base + ["--user"], base + ["--no-ask-password"]] if base else []):
        code, out = _run(cmd + ["show", UNIT, "-p", "LoadState"], timeout=8)
        if code == 0 and "LoadState=loaded" in out:
            _S["ctl"] = cmd
            break
    return _S["ctl"]


def binary():
    """Ollama-Programm, das AI Clips selbst starten kann: das eigene oder ein installiertes. Sonst None."""
    own = [os.path.join(OWN, "ollama.exe")] if NT else [os.path.join(OWN, "bin", "ollama")]
    if NT:
        own.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"))
    return next((p for p in own if os.path.isfile(p)), None) or shutil.which("ollama")


def _show():
    code, out = _run(_ctl() + ["show", UNIT, "-p", "ActiveState,InvocationID,RequiredBy,BoundBy"])
    return dict(l.split("=", 1) for l in out.splitlines() if "=" in l) if code == 0 else {}


def usual(url):
    """Ist das der übliche lokale Ollama-Port? Unter einer anderen Adresse startet AI Clips nichts."""
    u = urllib.parse.urlsplit(url)
    return u.hostname in ("127.0.0.1", "localhost") and u.port == 11434


def can_start(url):
    return usual(url) and bool(_ctl() or binary())


def game_mode():
    return os.path.exists(GAME_FILE)


def blocked():
    """Warum Ollama gerade nicht starten soll, als verständlicher Satz, oder ""."""
    if game_mode():
        return GAME_TEXT
    from . import comfy, llm
    g = comfy.gpu()
    if g["free_gb"] is None:
        return ""
    # Auf kleinen Karten passt das Modell nie ganz hinein, den Rest übernimmt der Prozessor
    need = min(NEED_SMALL.get(llm.settings()["model"], NEED_GB), 0.7 * g["total_gb"])
    if g["free_gb"] >= need:
        return ""
    who = ", ".join(u["name"] for u in g["users"][:3])
    return (f"Das Sprachmodell startet gerade nicht, weil die Grafikkarte belegt ist: {g['free_gb']:.0f} von "
            f"{g['total_gb']:.0f} GB sind frei, gebraucht werden etwa {need:.0f}." + (f" Belegt durch: {who}." if who else "")
            + " Schließ Spiele oder andere Programme mit viel Grafikspeicher und klick dann noch einmal.")


def start(alive, cancelled=None, wait=90):
    """Startet den Dienst oder das Programm und wartet auf alive(). -> True, wenn Ollama antwortet."""
    with _LOCK:
        if not _ctl():
            return _start_program(alive, cancelled, wait)
        before = _show()
        if before.get("ActiveState") not in ("active", "activating", "reloading"):
            code, out = _run(_ctl() + ["start", "--no-block", UNIT], timeout=30)
            if code != 0:
                print(f"Ollama ließ sich nicht starten: {out}", flush=True)
                return False
            end = time.time() + 10      # die neue InvocationID gibt es erst, wenn der Start läuft
            while time.time() < end:
                now = _show()
                if now.get("InvocationID") and now["InvocationID"] != before.get("InvocationID"):
                    _mark(now["InvocationID"])
                    break
                time.sleep(0.3)
        end = time.time() + wait
        while time.time() < end:
            if cancelled:
                cancelled()             # darf eine Ausnahme werfen; der Leerlauf-Wächter räumt dann auf
            if alive():
                touch()
                return True
            if _show().get("ActiveState") in ("failed", "inactive"):
                return False
            time.sleep(1)
        return False


def _start_program(alive, cancelled, wait):
    exe = binary()
    if not exe:
        return False
    if not ours():
        os.makedirs(os.path.join(BASE, "logs"), exist_ok=True)
        kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW} if NT else \
            {"start_new_session": True}
        try:
            with open(os.path.join(BASE, "logs", "ollama.log"), "wb") as log:
                p = subprocess.Popen([exe, "serve"], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                     env={**os.environ, "OLLAMA_HOST": "127.0.0.1:11434"}, **kw)
        except OSError as e:
            print(f"Ollama ließ sich nicht starten: {e}", flush=True)
            return False
        threading.Thread(target=p.wait, daemon=True).start()      # beendeten Prozess abräumen
        _mark(f"pid:{p.pid}")
    end = time.time() + wait
    while time.time() < end:
        if cancelled:
            cancelled()
        if alive():
            touch()
            return True
        if not ours():
            return False                # hat sich gleich wieder beendet, siehe logs/ollama.log
        time.sleep(0.5)
    return False


def _pid_runs(pid):
    """Läuft unter dieser Nummer noch Ollama? Nummern werden wiederverwendet, deshalb zählt auch der Name."""
    if NT:
        return "ollama" in _run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"])[1].lower()
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return b"ollama" in f.read()
    except OSError:
        return False


def _kill(pid):
    if NT:
        return _run(["taskkill", "/T", "/F", "/PID", str(pid)], timeout=30)
    try:
        os.killpg(pid, signal.SIGTERM)
        end = time.time() + 15
        while _pid_runs(pid) and time.time() < end:
            time.sleep(0.2)
        return (1, "beendet sich nicht") if _pid_runs(pid) else (0, "")
    except OSError as e:
        return 1, str(e)


def _write(text):
    os.makedirs(os.path.dirname(MARKER), exist_ok=True)
    with open(MARKER, "w", encoding="utf-8") as f:
        f.write(text)


def _mark(invocation):
    _write(invocation)
    touch()
    _watch()


def _unmark():
    if os.path.exists(MARKER):
        os.remove(MARKER)


def _marked():
    try:
        with open(MARKER, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def ours():
    """Läuft gerade genau der Ollama-Lauf, den AI Clips gestartet hat?"""
    mine = _marked()
    if mine.startswith("pid:"):
        if _pid_runs(mine[4:]):
            return True
        _unmark()
        return False
    if not mine or not _ctl():
        return False
    now = _show()
    if not now:
        return False                    # keine Antwort: lieber nichts anfassen, Merker behalten
    active = now.get("ActiveState") in ("active", "activating")
    if active and now.get("InvocationID") == mine:
        return True
    if game_mode():                     # ein Spiel hat unseren Lauf unterbrochen
        _write(GAME)
        return False
    if active and mine == GAME:         # der Spielmodus hat ihn danach wieder gestartet
        _write(now.get("InvocationID", ""))
        return True
    _unmark()                           # jemand hat ihn inzwischen gestoppt oder neu gestartet
    return False


def touch():
    """Bei jeder Anfrage von AI Clips aufrufen."""
    _S["last"] = time.time()


def _expires(text):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(Z|[+-]\d\d:\d\d)$", text or "")
    return dt.datetime.fromisoformat(m[1] + m[2].replace("Z", "+00:00")).timestamp() if m else None


def used_by_others(own_model):
    """Ist ein fremdes Modell geladen, oder wurde unseres später benutzt als von AI Clips?"""
    from . import llm
    try:
        loaded = llm.get_json(llm.DEFAULTS["url"] + "/api/ps").get("models") or []
    except (OSError, ValueError):
        return False                    # antwortet nicht (mehr)
    for m in loaded:
        if m.get("name") not in (own_model, own_model + ":latest"):
            return True
        until = _expires(m.get("expires_at"))
        if until is None or until > _S["last"] + KEEP_ALIVE + 20:
            return True
    if not _ctl():
        return False
    dependents = [u for k in ("RequiredBy", "BoundBy") for u in _show().get(k, "").split() if u.endswith(".service")]
    dependents += NEIGHBOURS
    return any(_run(_ctl() + ["is-active", u])[1] == "active" for u in dependents)


def stop_if_ours(own_model):
    """-> True, wenn gestoppt wurde."""
    with _LOCK:
        if not ours() or used_by_others(own_model):
            return False
        mine = _marked()
        code, out = _kill(int(mine[4:])) if mine.startswith("pid:") else _run(_ctl() + ["stop", UNIT], timeout=60)
        if code != 0:
            print(f"Ollama ließ sich nicht stoppen: {out}", flush=True)
            return False
        _unmark()
        return True


def _watch():
    """Wächter: stoppt nach IDLE Sekunden Leerlauf. Benutzt noch jemand Ollama, versucht er es später wieder."""
    if _S["watch"] and _S["watch"].is_alive():
        return

    def loop():
        from . import llm
        while os.path.exists(MARKER):
            time.sleep(10)
            if game_mode():
                ours()                  # merkt sich die Unterbrechung
            elif time.time() - _S["last"] >= IDLE:
                if llm.stop_service():
                    print("Ollama wieder gestoppt (von AI Clips gestartet, nicht mehr gebraucht).", flush=True)
                    return
                touch()                 # noch in Benutzung: später wieder nachsehen
    _S["watch"] = threading.Thread(target=loop, daemon=True)
    _S["watch"].start()


def adopt():
    """Beim Programmstart: einen Lauf, den AI Clips vor einem Neustart begonnen hat, weiter beaufsichtigen."""
    if os.path.exists(MARKER) and (ours() or game_mode()):
        touch()
        _watch()
