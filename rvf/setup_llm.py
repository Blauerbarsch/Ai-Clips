"""Einrichtung des lokalen Sprachmodells: Ollama und ein Modell, das zur Grafikkarte passt. Angemeldet in setup.PARTS.

- Ein vorhandenes Ollama (läuft, Dienst, Programm oder Container) wird benutzt. Dann fehlt höchstens das Modell.
- Ein Ollama, das als Benutzerdienst oder Container einem anderen Projekt gehört, bleibt unangetastet: kein Start, kein Download.
- Sonst kommt Ollama ohne Administratorrechte nach .tools/ollama. AI Clips startet es nur bei Bedarf (ollama_service.py).
- Modelle liegen am üblichen Ort von Ollama (~/.ollama/models), damit ein später installiertes Ollama sie mitbenutzt.
"""
import json
import os
import platform
import re
import shutil
import sys
import tarfile
import urllib.error
import zipfile

from . import comfy, llm
from . import ollama_service as service

NT = service.NT
# (ab so viel GB Grafikspeicher, Modell, Größe in MB)
MODELS = [(10.5, "gemma4:12b", 8000), (7.5, "gemma4:e4b-it-qat", 6100), (0, "gemma4:e2b-it-qat", 4300)]
ENGINE_MB = 2000 if NT else 1560
ENGINE_DISK_MB = 4500
RELEASE = "https://api.github.com/repos/ollama/ollama/releases/latest"
LICENSE = "Ollama: MIT, Gemma 4: Apache 2.0"
URL = "https://ollama.com/library/gemma4"


def recommend():
    """-> (Modell, MB, Hinweis, vorausgewählt?). Ohne Nvidia-Karte rechnet der Prozessor, das ist langsam."""
    total = comfy.gpu()["total_gb"]
    _, model, mb = next(m for m in MODELS if (total or 0) >= m[0])
    if total is None or total < 3.5:
        return model, mb, "Ohne passende Nvidia-Karte rechnet der Prozessor, ein Text dauert dann mehrere Minuten", False
    if model == MODELS[0][1]:
        return model, mb, "", True
    return model, mb, "Kleineres Modell, passend zu deiner Grafikkarte. Es schreibt etwas einfacher", True


def _on_disk(model):
    """Liegt das Modell schon im üblichen Ordner? Nötig, solange Ollama aus ist."""
    root = os.environ.get("OLLAMA_MODELS") or os.path.join(os.path.expanduser("~"), ".ollama", "models")
    name, _, tag = model.partition(":")
    name = name if "/" in name else f"library/{name}"
    return any(os.path.isfile(os.path.join(root, *place, *name.split("/"), tag or "latest"))
               for place in (("manifests", "registry.ollama.ai"), ("manifests-v2", "ollama.com"),
                             ("manifests-v2", "registry.ollama.ai")))


def _container():
    """Name eines vorhandenen Ollama-Containers (auch ausgeschaltet), sonst "". In einer Distrobox auf dem Hauptsystem."""
    host = shutil.which("distrobox-host-exec") if os.path.exists("/run/.containerenv") else None
    for tool in ("podman", "docker"):
        if not host and not shutil.which(tool):
            continue
        code, out = service._run([*([host] if host else []), tool, "ps", "-a", "--format", "{{.Names}} {{.Image}}"], timeout=8)
        if code == 0:
            for line in out.splitlines():
                if re.search(r"(^|[/ ])ollama(/ollama)?([:@ ]|$)", line):
                    return line.split()[0]
    return ""


def _host_answers():
    """In einer Distrobox: Ohne Antwort vom Hauptsystem ist unklar, ob es dort schon ein Ollama gibt."""
    host = shutil.which("distrobox-host-exec") if os.path.exists("/run/.containerenv") else None
    return not host or service._run([host, "true"], timeout=8)[0] == 0


def _foreign():
    """Gehört das Ollama hier einem anderen Projekt? (Benutzerdienst, zum Beispiel „lokale ki“)"""
    ctl = service._ctl()
    return bool(ctl) and "--user" in ctl


def _supported():
    return platform.machine().lower() in ("x86_64", "amd64") and (NT or sys.platform == "linux")


def check(base, cfg):
    from . import setup
    s, st = llm.settings(), llm.status()

    def item(state, text, actions=()):
        return setup._item("llm", "Lokales Sprachmodell", state, text, need=False, actions=actions,
                           why="Schreibt und bearbeitet Storys auf deinem Rechner, kostenlos und ohne Internet.")
    if st["state"] == "ready" and s["provider"] == "local":
        return item("ok", st["message"])
    if s["provider"] == "local" and not service.usual(s["url"]):
        return item("warn", st["message"])           # eigene Adresse: da mischt sich AI Clips nicht ein
    if _foreign():
        return item("ok" if st["state"] == "standby" else "warn", st["message"])
    probe = llm._probe({"url": llm.DEFAULTS["url"]})
    model, mb, note, auto = recommend()
    have = bool(probe or service._ctl() or service.binary())
    # Ein Systemdienst zeigt seine Modelle erst, wenn er läuft
    there = [m for m in dict.fromkeys((s["model"], model)) if (llm._has(probe[1], m) if probe else _on_disk(m))]
    if have and (s["model"] in there or service._ctl() and not probe):
        return item("ok", st["message"] if s["provider"] == "local" else "Vorhanden, gewählt ist gerade Claude.")
    if not have:
        if not _host_answers():
            return item("warn", "Gerade lässt sich nicht prüfen, ob es Ollama schon gibt. Bitte später „Neu prüfen“.")
        name = _container()
        if name:
            return item("warn", f"Ollama ist als Container „{name}“ vorhanden, läuft aber nicht. Starte ihn, dann benutzt AI Clips "
                                "ihn mit.")
        if not _supported():
            return item("warn", "Für dieses System lädt AI Clips Ollama nicht selbst. Du bekommst es kostenlos auf ollama.com.")
    engine, engine_disk = (0, 0) if have else (ENGINE_MB, ENGINE_DISK_MB)
    mb = 0 if model in there else mb
    what = f"Modell {model}" if have else f"Ollama und das Modell {model}"
    return item("warn", "Ollama ist da, es fehlt nur noch ein Modell." if have else
                "Noch nicht eingerichtet. Eigene Texte und die Story-Sammlung gehen auch ohne.",
                [setup._action("llm", "Sprachmodell einrichten", what, download=engine + mb, disk=engine_disk + mb,
                               target="Modell im Ordner .ollama" if have else service.OWN, license=LICENSE, url=URL,
                               auto=auto and s["provider"] == "local", note=note)])


def install(task, base, cfg):
    from . import setup
    if _foreign():
        raise setup.SetupError("Ollama gehört hier zu einem anderen Projekt, AI Clips ändert daran nichts.")
    model, mb, _, _ = recommend()
    url = llm.DEFAULTS["url"]
    alive = lambda: llm._probe({"url": url}) is not None       # noqa: E731
    first = 0
    if not (alive() or service._ctl() or service.binary()):
        if not _host_answers() or _container():
            raise setup.SetupError("Ollama gibt es hier schon, es läuft nur nicht. Bitte starte es von Hand.")
        task.label = "Ollama"
        first = _engine(task, setup, mb * 10**6)
    if not alive():
        task.label = "Sprachmodell startet"
        if not service.start(alive, task.alive):
            raise setup.SetupError("Ollama ließ sich nicht starten. Mehr dazu steht in logs/ollama.log.")
    task.label = f"Modell {model}"
    if not llm._has(llm._probe({"url": url})[1], model):
        _pull(task, setup, url, model, first, first + mb * 10**6)
    if llm.settings()["model"] != model:
        llm.save_settings({"model": model})
    service.touch()


def _engine(task, setup, rest):
    """Lädt das offizielle Ollama-Paket. Größe und Prüfsumme nennt GitHub zur jeweils neuesten Version."""
    name = "ollama-windows-amd64.zip" if NT else "ollama-linux-amd64.tar.zst"
    try:
        with setup._open(RELEASE) as r:
            asset = next((a for a in json.load(r)["assets"] if a["name"] == name), None)
    except (OSError, ValueError, KeyError) as e:
        raise setup.SetupError(f"Ollama ist gerade nicht erreichbar ({getattr(e, 'reason', e)}). Bitte später noch einmal "
                               "versuchen.") from e
    sha = str((asset or {}).get("digest") or "").removeprefix("sha256:")
    if len(sha) != 64:
        raise setup.SetupError("Für dieses System gibt es kein fertiges Ollama-Paket.")
    pack, tmp = service.OWN + "-" + sha[:12] + "." + name.split(".", 1)[1], service.OWN + ".neu"
    if not os.path.exists(pack):
        setup._download(task, asset["browser_download_url"], pack, asset["size"], sha, total=asset["size"] + rest)
    task.say("Entpacke Ollama …")
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        if NT:
            with zipfile.ZipFile(pack) as z:
                for m in z.infolist():
                    task.alive()
                    z.extract(m, tmp)
        else:
            with open(pack, "rb") as f, _zstd(task, setup)(f) as raw, tarfile.open(fileobj=raw, mode="r|") as t:
                for m in t:
                    task.alive()
                    t.extract(m, tmp, filter="tar")
    except OSError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        raise setup.SetupError("Kein Speicherplatz mehr frei." if e.errno == 28 else f"Entpacken fehlgeschlagen: {e}") from e
    shutil.rmtree(service.OWN, ignore_errors=True)
    os.replace(tmp, service.OWN)
    os.remove(pack)
    return asset["size"]


def _zstd(task, setup):
    """Leser für .zst: ab Python 3.14 eingebaut, sonst das Paket zstandard."""
    try:
        from compression import zstd
        return zstd.open
    except ImportError:
        pass
    try:
        import zstandard
    except ImportError:
        setup._run(task, [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "zstandard"])
        import importlib
        importlib.invalidate_caches()
        import zstandard
    return lambda f: zstandard.ZstdDecompressor().stream_reader(f)


def _pull(task, setup, url, model, done, total):
    """Ollama lädt und prüft das Modell selbst. Nach einem Abbruch geht es dort weiter."""
    task.say(f"Lade {model}")
    parts, last = {}, ""
    try:
        with llm._open(url + "/api/pull", {"model": model, "stream": True}, timeout=300) as r:
            for line in r:                # Schließen der Verbindung bricht den Download ab
                task.alive()
                service.touch()
                d = json.loads(line)
                if d.get("error"):
                    raise setup.SetupError(f"Das Modell ließ sich nicht laden: {d['error']}")
                if d.get("digest") and d.get("total"):
                    parts[d["digest"]] = d.get("completed", 0)
                    task.pct = min(99.0, round(100 * (done + sum(parts.values())) / total, 1))
                elif d.get("status") != last:
                    last = d.get("status")
                    task.say(last)
    except urllib.error.HTTPError as e:
        raise setup.SetupError(f"Das Modell ließ sich nicht laden: {e.read().decode('utf-8', 'replace')[:200]}") from e
    except (OSError, ValueError) as e:
        raise setup.SetupError(f"Der Download wurde unterbrochen ({e}). Ein neuer Versuch macht dort weiter.") from e
    if last != "success":
        raise setup.SetupError("Der Download wurde unterbrochen. Ein neuer Versuch macht dort weiter.")


STEPS = {"llm": (install, "Sprachmodell")}
