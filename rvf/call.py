"""Startet Pipeline-Funktionen im eigenen Python (.venv) – so braucht ComfyUI keine zusätzlichen Pakete.
Aufruf: python -m rvf.call < {"fn": "make_video"|"write_story", "kwargs": {...}}  ->  letzte Zeile = JSON-Ergebnis"""
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)


def main():
    req = json.load(sys.stdin)
    kw = req.get("kwargs", {})
    if req["fn"] == "write_story":
        from rvf import llm, storygen
        try:
            res = storygen.write_story(**kw)
        finally:
            llm.unload()   # ComfyUI braucht danach den Grafikspeicher
    elif req["fn"] == "make_video":
        import factory
        from rvf import jobs
        cfg = factory.load_cfg(os.path.join(BASE, "config.yaml"))
        res = jobs.make_video(BASE, cfg, log=lambda m: print(m, flush=True), **kw)
    else:
        raise SystemExit("unbekannte Funktion")
    print("RVF_RESULT " + json.dumps(res))


if __name__ == "__main__":
    main()
