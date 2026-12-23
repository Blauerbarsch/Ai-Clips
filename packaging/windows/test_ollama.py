"""Teil von test.ps1: lädt Ollama wie die Einrichtung, startet es und beendet es wieder. Ohne Modell (mehrere GB)."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.getcwd())
from rvf import llm, ollama_service, setup, setup_llm  # noqa: E402

task = setup.Task(["llm"])
t = time.time()
size = setup_llm._engine(task, setup, 0)
print(f"geladen und entpackt: {size / 1e6:.0f} MB in {time.time() - t:.0f} s, Programm: {ollama_service.binary()}")


def alive():
    return llm._probe({"url": llm.DEFAULTS["url"]}) is not None


t = time.time()
ok = ollama_service.start(alive)
print(f"antwortet: {ok} nach {time.time() - t:.0f} s")
if not ok:
    with open(os.path.join("logs", "ollama.log"), encoding="utf-8", errors="replace") as f:
        print(f.read()[-3000:])
subprocess.run(["taskkill", "/F", "/T", "/IM", "ollama.exe"], capture_output=True)
time.sleep(2)
sys.exit(0 if ok and not alive() else 1)
