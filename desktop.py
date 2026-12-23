"""Öffnet AI Clips im eigenen Fenster: python desktop.py [--url http://127.0.0.1:8765] [--check]
Rückgabewert ungleich 0: Fenster nicht möglich, das Startskript nimmt dann den Browser."""
import argparse
import importlib
import os
import sys
import traceback


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8765")
    ap.add_argument("--check", action="store_true", help="nur prüfen, ob alles Nötige installiert ist")
    args = ap.parse_args()
    try:
        shell = importlib.import_module("rvf.window." + ("windows" if os.name == "nt" else "linux"))
        return 0 if args.check else shell.run(args.url)
    except Exception:
        if not args.check:
            traceback.print_exc()
        return 3


if __name__ == "__main__":
    sys.exit(main())
