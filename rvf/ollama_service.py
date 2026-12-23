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
"""
import datetime as dt
import json
import os
import re
import shutil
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
IDLE = 180            # so viele Sekunden ohne Anfrage, dann wird gestoppt
NEED_GB = 8           # freier Grafikspeicher für gemma4:12b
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


def _show():
    code, out = _run(_ctl() + ["show", UNIT, "-p", "ActiveState,InvocationID,RequiredBy,BoundBy"])
    return dict(l.split("=", 1) for l in out.splitlines() if "=" in l) if code == 0 else {}


def can_start(url):
    """Nur der übliche lokale Ollama-Port gehört zum Dienst; eine andere Adresse startet AI Clips nicht."""
    u = urllib.parse.urlsplit(url)
    return u.hostname in ("127.0.0.1", "localhost") and u.port == 11434 and _ctl() is not None


def game_mode():
    return os.path.exists(GAME_FILE)


def blocked():
    """Warum Ollama gerade nicht starten soll, als verständlicher Satz, oder ""."""
    if game_mode():
        return GAME_TEXT
    from . import comfy
    g = comfy.gpu()
    if g["free_gb"] is None or g["free_gb"] >= NEED_GB:
        return ""
    who = ", ".join(u["name"] for u in g["users"][:3])
    return (f"Das Sprachmodell startet gerade nicht, weil die Grafikkarte belegt ist: {g['free_gb']:.0f} von "
            f"{g['total_gb']:.0f} GB sind frei, gebraucht werden etwa {NEED_GB}." + (f" Belegt durch: {who}." if who else "")
            + " Schließ Spiele oder andere Programme mit viel Grafikspeicher und klick dann noch einmal.")


def start(alive, cancelled=None, wait=90):
    """Startet den Dienst und wartet auf alive(). -> True, wenn Ollama antwortet."""
    with _LOCK:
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


def ours():
    """Läuft gerade genau der Ollama-Lauf, den AI Clips gestartet hat?"""
    try:
        with open(MARKER, encoding="utf-8") as f:
            mine = f.read().strip()
    except OSError:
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
        loaded = llm.get_json("http://127.0.0.1:11434/api/ps").get("models") or []
    except (OSError, ValueError):
        return False                    # antwortet nicht (mehr)
    for m in loaded:
        if m.get("name") not in (own_model, own_model + ":latest"):
            return True
        until = _expires(m.get("expires_at"))
        if until is None or until > _S["last"] + KEEP_ALIVE + 20:
            return True
    dependents = [u for k in ("RequiredBy", "BoundBy") for u in _show().get(k, "").split() if u.endswith(".service")]
    dependents += NEIGHBOURS
    return any(_run(_ctl() + ["is-active", u])[1] == "active" for u in dependents)


def stop_if_ours(own_model):
    """-> True, wenn gestoppt wurde."""
    with _LOCK:
        if not ours() or used_by_others(own_model):
            return False
        code, out = _run(_ctl() + ["stop", UNIT], timeout=60)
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
