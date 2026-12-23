"""Aktualisieren-Knopf: holt die neueste Version aus dem Git-Repo (ai-clips) und startet die Oberfläche neu.
Eigene Dateien bleiben unberührt: config.local.yaml, output/, cache/, models/, factory.db sind in .gitignore."""
import os
import shutil
import subprocess
import sys


def _git(base, *args, check=True):
    r = subprocess.run(["git", "-C", base, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or f"git {' '.join(args)} fehlgeschlagen")
    return r.stdout.strip()


def version(base):
    if not os.path.isdir(os.path.join(base, ".git")):
        return {"version": "ohne Git installiert", "date": ""}
    try:
        return {"version": _git(base, "rev-parse", "--short", "HEAD"),
                "date": _git(base, "log", "-1", "--format=%cd", "--date=format:%d.%m.%Y %H:%M")}
    except Exception as e:
        return {"version": "?", "date": str(e)}


def check(base):
    """Wie viele neue Versionen liegen im Repo? (für den Zähler in der Seitenleiste)"""
    if not os.path.isdir(os.path.join(base, ".git")):
        return {"behind": 0, "error": "kein Git-Klon"}
    try:
        branch = _git(base, "rev-parse", "--abbrev-ref", "HEAD")
        _git(base, "fetch", "--quiet", "origin", branch)
        start = "HEAD"
        if _git(base, "merge-base", "HEAD", "FETCH_HEAD", check=False) != _git(base, "rev-parse", "HEAD"):
            start = _rewritten_twin(base, _git(base, "rev-parse", "HEAD"), _git(base, "rev-parse", "FETCH_HEAD")) or "HEAD"
        return {"behind": int(_git(base, "rev-list", "--count", f"{start}..FETCH_HEAD") or 0),
                "log": _git(base, "log", "--format=%s", f"{start}..FETCH_HEAD").splitlines()[:10]}
    except Exception as e:
        return {"behind": 0, "error": str(e)[:200]}


def _run(cmd, cwd, log):
    log.append("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    log.append((r.stdout + r.stderr).strip()[-800:])
    if r.returncode != 0:
        raise RuntimeError(f"Befehl fehlgeschlagen: {' '.join(cmd)}")


def _rewritten_twin(base, old, new):
    """Findet im neuen Verlauf den Commit mit exakt denselben Dateien wie der installierte Stand."""
    tree = _git(base, "rev-parse", f"{old}^{{tree}}")
    for line in _git(base, "log", "--format=%H %T", "-n", "400", new).splitlines():
        h, t = line.split()
        if t == tree:
            return h
    return None


def update(base):
    if not os.path.isdir(os.path.join(base, ".git")):
        return {"ok": False, "message": "Dieser Ordner ist kein Git-Klon. Bitte einmal neu mit install.sh einrichten."}
    log = []
    old = _git(base, "rev-parse", "HEAD")
    branch = _git(base, "rev-parse", "--abbrev-ref", "HEAD")
    _git(base, "fetch", "--quiet", "origin", branch)
    new = _git(base, "rev-parse", "FETCH_HEAD")
    if old == new:
        return {"ok": True, "message": "Schon auf dem neuesten Stand.", "restart": False, **version(base)}
    dirty = _git(base, "status", "--porcelain", "--untracked-files=no")
    stashed = False
    if dirty:  # versehentlich geänderte Programmdateien sichern statt Update abzubrechen
        _git(base, "stash", "push", "-m", "vor Aktualisierung gesichert")
        stashed = True
    try:
        _git(base, "merge", "--ff-only", new)
    except Exception:
        twin = _rewritten_twin(base, old, new)
        if not twin:
            if stashed:
                _git(base, "stash", "pop")
            raise RuntimeError("Der neue Stand passt nicht zum installierten. Bitte Bescheid geben, nichts wurde geändert.")
        # Der Verlauf im Repo wurde neu geschrieben (gleiche Dateien, andere Commit-Texte):
        # auf den passenden neuen Commit springen, lokale Änderungen bleiben (reset --keep), dann normal weiter.
        log.append(f"Verlauf im Repo wurde neu geschrieben: {old[:7]} entspricht {twin[:7]}")
        _git(base, "reset", "--keep", twin)
        _git(base, "merge", "--ff-only", new)
        old = twin
    changed = _git(base, "diff", "--name-only", old, "HEAD").splitlines()
    py = sys.executable
    if "requirements.txt" in changed:
        uv = shutil.which("uv")
        _run([uv, "pip", "install", "--python", py, "-r", "requirements.txt"] if uv
             else [py, "-m", "pip", "install", "-r", "requirements.txt"], base, log)
    npm = shutil.which("npm", path=os.environ.get("RVF_NODE_PATH", "") + os.pathsep + os.environ.get("PATH", ""))
    for sub in ("cartoon", "lowpoly"):
        if any(c.startswith(f"{sub}/package") for c in changed) and npm:
            _run([npm, "install", "--no-audit", "--no-fund"], os.path.join(base, sub), log)
    msg = f"Aktualisiert: {len(changed)} Dateien geändert. Die Oberfläche startet neu …"
    if stashed:
        msg += " Deine Änderungen an Programmdateien liegen gesichert in „git stash“."
    return {"ok": True, "message": msg, "restart": True, "log": log, **version(base)}


def restart():
    os.execv(sys.executable, [sys.executable] + sys.argv)
