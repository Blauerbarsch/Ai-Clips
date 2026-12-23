"""ComfyUI aus AI Clips heraus starten und stoppen.

- Status: läuft es, wer hat es gestartet, wie viel Grafikspeicher ist frei, wer belegt ihn.
- start()/stop(): Knöpfe in der Oberfläche. Gestoppt wird nur ein ComfyUI, das AI Clips selbst gestartet hat.
- with need(log): für Funktionen, die ComfyUI brauchen. Startet es bei Bedarf, wartet, bis es bereit ist,
  und beendet es danach wieder (nur wenn AI Clips es gestartet hat), damit der Grafikspeicher frei wird.

Einstellungen (config.yaml / config.local.yaml, Abschnitt global.comfy):
  dir:   Ordner von ComfyUI               (Standard ~/ComfyUI)
  start: Startbefehl in diesem Ordner     (Standard start.sh, unter Windows run_nvidia_gpu.bat)
  url:   Adresse                          (Standard http://127.0.0.1:8188 oder COMFY_URL)
  min_free_gb: so viel Grafikspeicher muss frei sein (Standard 10)
"""
import contextlib
import json
import os
import shutil
import signal
import subprocess
import threading
import time
import urllib.request

_STATE = {"proc": None, "started_at": 0, "log": None}
_LOCK = threading.Lock()


def settings(cfg):
    c = (cfg.get("global", {}) or {}).get("comfy", {}) or {}
    d = os.path.expanduser(c.get("dir") or "~/ComfyUI")
    start = c.get("start") or ("run_nvidia_gpu.bat" if os.name == "nt" else "start.sh")
    url = (os.environ.get("COMFY_URL") or c.get("url") or "http://127.0.0.1:8188").rstrip("/")
    return {"dir": d, "start": start, "url": url, "min_free_gb": float(c.get("min_free_gb", 10))}


def running(url, timeout=0.8):
    try:
        urllib.request.urlopen(url + "/system_stats", timeout=timeout)
        return True
    except Exception:
        return False


def ours():
    p = _STATE["proc"]
    return bool(p and p.poll() is None)


def _smi():
    """nvidia-smi direkt oder, in einer Distrobox ohne eigenes nvidia-smi, über den Host."""
    smi = shutil.which("nvidia-smi")
    if smi:
        return [smi]
    host = shutil.which("distrobox-host-exec")
    if host and os.path.exists("/run/.containerenv"):
        return [host, "nvidia-smi"]
    return None


def gpu():
    """Grafikspeicher und wer ihn gerade nutzt (nvidia-smi und geladene Ollama-Modelle). Nie ein Fehler."""
    info = {"ok": False, "total_gb": None, "used_gb": None, "free_gb": None, "util": None, "users": []}
    smi = _smi()
    if smi:
        try:
            out = subprocess.run(smi + ["--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=8,
                                 stdin=subprocess.DEVNULL).stdout.strip().splitlines()[0]
            used, total, util = (x.strip() for x in out.split(","))
            used, total = float(used) / 1024, float(total) / 1024
            info.update(ok=True, used_gb=round(used, 1), total_gb=round(total, 1), free_gb=round(total - used, 1),
                        util=int(util) if util.isdigit() else None)
            apps = subprocess.run(smi + ["--query-compute-apps=pid,process_name,used_memory",
                                         "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8,
                                  stdin=subprocess.DEVNULL).stdout
            for line in apps.strip().splitlines():
                parts = [x.strip() for x in line.split(",")]
                if len(parts) >= 3 and parts[-1].replace(".", "").isdigit():
                    name = ",".join(parts[1:-1]).split(" --")[0].strip()   # Startoptionen weg
                    name = os.path.basename(name) or name
                    info["users"].append({"name": name[:40], "gb": round(float(parts[-1]) / 1024, 1)})
        except Exception:
            pass
    try:  # Ollama (z. B. vom Projekt „lokale ki“): geladene Modelle belegen auch Grafikspeicher
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=0.8) as r:
            for m in json.load(r).get("models", []):
                info["users"].append({"name": f"Ollama: {m.get('name')}", "gb": round(m.get("size_vram", 0) / 1e9, 1)})
    except Exception:
        pass
    return info


def status(cfg):
    s = settings(cfg)
    up = running(s["url"])
    g = gpu()
    installed = os.path.isfile(os.path.join(s["dir"], s["start"]))
    enough = None if g["free_gb"] is None else g["free_gb"] >= s["min_free_gb"]
    return {"running": up, "ours": ours(), "starting": ours() and not up, "installed": installed,
            "dir": s["dir"], "url": s["url"], "gpu": g, "min_free_gb": s["min_free_gb"], "enough_vram": enough}


def start(cfg, base, log=print, wait=180, force=False):
    """Startet ComfyUI im Hintergrund und wartet, bis es antwortet. Gibt True zurück, wenn AI Clips es gestartet hat."""
    s = settings(cfg)
    with _LOCK:
        if running(s["url"]):
            return False
        if not ours():
            script = os.path.join(s["dir"], s["start"])
            if not os.path.isfile(script):
                raise RuntimeError(f"ComfyUI nicht gefunden: {script}. Ordner in den Einstellungen "
                                   "(global.comfy.dir in config.local.yaml) anpassen.")
            g = gpu()
            if not force and g["free_gb"] is not None and g["free_gb"] < s["min_free_gb"]:
                who = ", ".join(f"{u['name']} ({u['gb']} GB)" for u in g["users"]) or "unbekannt"
                raise RuntimeError(f"Zu wenig freier Grafikspeicher: {g['free_gb']} von {g['total_gb']} GB frei, "
                                   f"gebraucht werden etwa {s['min_free_gb']:.0f} GB. Belegt durch: {who}.")
            try:  # das lokale Sprachmodell aus dem Grafikspeicher holen, ComfyUI braucht ihn
                from . import llm
                llm.unload(log)
            except Exception:
                pass
            os.makedirs(os.path.join(base, "logs"), exist_ok=True)
            lf = open(os.path.join(base, "logs", "comfyui.log"), "a", encoding="utf-8")
            if os.name == "nt":
                cmd, kw = ["cmd", "/c", script], {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
            else:
                cmd, kw = ["bash", script], {"start_new_session": True}
            log("ComfyUI wird gestartet …")
            _STATE.update(proc=subprocess.Popen(cmd, cwd=s["dir"], stdout=lf, stderr=subprocess.STDOUT,
                                                stdin=subprocess.DEVNULL, **kw),
                          started_at=time.time(), log=lf)
    t0 = time.time()
    while time.time() - t0 < wait:
        if running(s["url"], timeout=2):
            log(f"ComfyUI ist bereit ({time.time() - t0:.0f} s).")
            return True
        if not ours():
            raise RuntimeError("ComfyUI hat sich beim Start beendet. Details in logs/comfyui.log.")
        time.sleep(2)
    stop(cfg)
    raise RuntimeError(f"ComfyUI war nach {wait} s nicht bereit und wurde wieder beendet. Details in logs/comfyui.log.")


def stop(cfg=None, log=print):
    """Beendet nur ein ComfyUI, das AI Clips selbst gestartet hat."""
    with _LOCK:
        p = _STATE["proc"]
        if not (p and p.poll() is None):
            _STATE["proc"] = None
            return False
        log("ComfyUI wird beendet …")
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            else:
                os.killpg(p.pid, signal.SIGTERM)
            p.wait(timeout=20)
        except Exception:
            try:
                os.killpg(p.pid, signal.SIGKILL) if os.name != "nt" else p.kill()
            except Exception:
                pass
        if _STATE["log"]:
            _STATE["log"].close()
        _STATE.update(proc=None, log=None)
        return True


@contextlib.contextmanager
def need(cfg, base, log=print):
    """Für Funktionen, die ComfyUI brauchen: bei Bedarf starten und danach wieder beenden."""
    from . import llm
    with llm.gpu_reserved():  # Textbearbeitung wartet, solange ComfyUI die Grafikkarte braucht
        started = start(cfg, base, log=log)
        try:
            yield
        finally:
            if started:
                stop(cfg, log=log)
