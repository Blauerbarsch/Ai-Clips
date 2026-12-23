"""Aktualisieren-Knopf: holt die neueste Version und startet die Oberfläche neu.

- Git-Klon (Linux, install.sh): neueste Version aus dem Repo (ai-clips).
- Windows-Setup (release.json statt .git): neuestes Setup aus den GitHub-Releases, mit geprüfter Prüfsumme. Das Setup
  tauscht nur Programmdateien und startet AI Clips danach wieder.
Eigene Dateien bleiben unberührt: config.local.yaml, output/, cache/, models/, factory.db sind in .gitignore."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request


def _git(base, *args, check=True):
    r = subprocess.run(["git", "-C", base, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or f"git {' '.join(args)} fehlgeschlagen")
    return r.stdout.strip()


# ---------------------------------------------------------------- Windows-Setup
def release(base):
    """Inhalt von release.json, wenn AI Clips über das Setup installiert wurde, sonst None."""
    if os.path.exists(os.path.join(base, ".git")):
        return None
    try:
        with open(os.path.join(base, "release.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _key(v):
    """Vergleichbare Version: 0.1.0-beta.2 < 0.1.0-beta.10 < 0.1.0. None, wenn es keine Version ist."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:-(.+))?", v or "")
    if not m:
        return None
    pre = tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in m[4].split(".")) if m[4] else ()
    return tuple(int(x) for x in m.groups()[:3]), not pre, pre


def newer_releases(rel):
    """Neuere Versionen mit Setup-Datei, neueste zuerst. Vorab-Versionen nur, wenn schon eine installiert ist."""
    url = os.environ.get("AICLIPS_UPDATE_URL") or f"https://api.github.com/repos/{rel['repo']}/releases?per_page=30"
    req = urllib.request.Request(url, headers={"User-Agent": "ai-clips", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            found = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError("Neue Versionen sind noch nicht öffentlich abrufbar." if e.code == 404 else
                           f"GitHub antwortet gerade nicht (Fehler {e.code}). Bitte später noch einmal versuchen.") from e
    except (OSError, ValueError) as e:
        raise RuntimeError("GitHub ist nicht erreichbar. Bitte die Internetverbindung prüfen.") from e
    now, out = _key(rel["version"]), []
    for r in found:
        k = _key(r.get("tag_name"))
        if not k or k <= now or r.get("draft") or (not k[1] and now[1]):
            continue
        for a in r.get("assets", []):
            if re.fullmatch(r"AI-Clips-Setup-.+\.exe", a["name"]) and str(a.get("digest")).startswith("sha256:"):
                out.append({"key": k, "version": r["tag_name"].lstrip("v"), "url": a["browser_download_url"],
                            "size": a["size"], "sha": a["digest"][7:], "text": (r.get("body") or "").strip()})
                break
    return sorted(out, key=lambda x: x["key"], reverse=True)


def setup_file(new):
    return os.path.join(tempfile.gettempdir(), "ai-clips-update", f"AI-Clips-Setup-{new['version']}.exe")


def run_setup(path):
    """Startet das Setup losgelöst. Es beendet AI Clips, tauscht die Programmdateien und startet es wieder."""
    log = os.path.join(os.path.dirname(path), "setup.log")
    subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log}"], close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) |
                     getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


# ---------------------------------------------------------------- gemeinsam
def version(base):
    rel = release(base)
    if rel:
        return {"version": rel["version"], "date": rel.get("date", "")}
    if not os.path.isdir(os.path.join(base, ".git")):
        return {"version": "ohne Git installiert", "date": ""}
    try:
        return {"version": _git(base, "rev-parse", "--short", "HEAD"),
                "date": _git(base, "log", "-1", "--format=%cd", "--date=format:%d.%m.%Y %H:%M")}
    except Exception as e:
        return {"version": "?", "date": str(e)}


def check(base):
    """Wie viele neue Versionen liegen im Repo? (für den Zähler in der Seitenleiste)"""
    rel = release(base)
    if rel:
        try:
            new = newer_releases(rel)
        except RuntimeError as e:
            return {"behind": 0, "log": [], "error": str(e)}
        return {"behind": len(new), "error": "", "log": [line for n in new for line in ("Version " + n["version"], n["text"], "") if line]}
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
