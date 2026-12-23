"""Startet AI Clips aus dem Windows-Setup: Oberfläche im Hintergrund, dann das Programmfenster (notfalls der Browser).
Wird das Fenster geschlossen, läuft kein Auftrag mehr und ist nichts geplant, beendet sich auch die Oberfläche.
Aufruf durch das Symbol: pythonw.exe launch.py
Aufruf nach der Anmeldung (Schalter im Planer): pythonw.exe launch.py --background, dann ohne Fenster"""
import json
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
URL = f"http://127.0.0.1:{os.environ.get('AICLIPS_PORT') or 8765}"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ask(path, timeout):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(URL + path, timeout=timeout) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None


def up():
    """Kurze Abfrage. /api/status braucht unter Windows mehrere Sekunden, wenn ComfyUI und Ollama aus sind."""
    return bool(ask("/api/version", 2))


def quit_server():
    req = urllib.request.Request(URL + "/api/quit", data=b"{}", headers={"Content-Type": "application/json"})
    try:
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5).close()
    except OSError:
        pass


def python():
    """python.exe neben pythonw.exe: hat eine Ausgabe fürs Protokoll, das Fenster dazu unterdrückt NO_WINDOW."""
    exe = os.path.join(os.path.dirname(sys.executable), "python.exe")
    return exe if os.path.isfile(exe) else sys.executable


def environment():
    env = {**os.environ, "PYTHONUTF8": "1"}      # Umlaute in Protokollen und Dateien
    node = os.path.join(BASE, ".tools", "node")
    env["PATH"] = node + os.pathsep + env.get("PATH", "")
    try:
        with open(os.path.join(BASE, ".tools", "env.json"), encoding="utf-8") as f:
            env.update({k: v for k, v in json.load(f).items() if k != "path" and v})
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(os.path.expanduser("~"), ".config", "ai-clips", "api_key"), encoding="utf-8") as f:
            env["ANTHROPIC_API_KEY"] = f.read().strip()
    except OSError:
        pass
    return env


def spawn(log, *args):
    os.makedirs(os.path.join(BASE, "logs"), exist_ok=True)
    with open(os.path.join(BASE, "logs", log), "a", encoding="utf-8") as f:
        return subprocess.Popen([python(), *args], cwd=BASE, env=environment(), stdin=subprocess.DEVNULL, stdout=f,
                                stderr=subprocess.STDOUT, creationflags=NO_WINDOW)


def window_open():
    """Ist noch ein AI-Clips-Fenster offen? (Kennzeichen aus rvf/window/windows.py)"""
    if os.name != "nt":
        return False
    import ctypes
    k = ctypes.windll.kernel32
    k.OpenMutexW.restype = ctypes.c_void_p
    h = k.OpenMutexW(0x00100000, False, "AIClipsWindow")
    if h:
        k.CloseHandle(ctypes.c_void_p(h))
    return bool(h)


def main():
    server = None
    if not up():
        server = spawn("ui.log", "factory.py", "ui", "--port", URL.rsplit(":", 1)[1])
        end = time.time() + 90      # der erste Start dauert länger, weil der Virenscanner alles einmal ansieht
        while not up() and server.poll() is None and time.time() < end:
            time.sleep(0.4)
    if "--background" not in sys.argv and spawn("window.log", "desktop.py", "--url", URL).wait():
        webbrowser.open(URL)        # ohne eigenes Fenster bleibt die Oberfläche an, solange der PC läuft
        return
    while server and server.poll() is None:
        st = ask("/api/status", 30)
        if st and not st["active"] and not st["setup"] and not st.get("planned") and not window_open():
            quit_server()
        time.sleep(3)


if __name__ == "__main__":
    main()
