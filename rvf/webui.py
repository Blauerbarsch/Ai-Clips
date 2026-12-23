"""Kleine Browser-Oberfläche: python factory.py ui  ->  http://127.0.0.1:8765"""
import json
import os
import queue
import threading
import time
import traceback
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import jobs, storygen, updater

JOBS, ORDER, Q = {}, [], queue.Queue()


def _worker(base, cfg):
    while True:
        jid = Q.get()
        j = JOBS[jid]
        j["status"] = "läuft"
        j["started"] = time.time()

        def log(msg):
            j["log"].append(str(msg))

        try:
            p = j["params"]
            outs = jobs.make_video(base, cfg, p["title"], p["body"], p["profile"], p["format"], p["quality"],
                                   p["parts"], float(p["part_seconds"]) + 5, p.get("voice") or None,
                                   float(p["speed"]) if p.get("speed") else None, bool(p.get("captions", True)),
                                   p.get("visual", "cartoon"), log=log)
            j["outputs"] = [os.path.relpath(o, cfg["global"]["output_dir"]) for o in outs]
            j["status"] = "fertig"
        except Exception as e:
            j["status"] = "Fehler"
            log(f"{e}\n{traceback.format_exc(limit=3)}")
        j["finished"] = time.time()


def serve(base, cfg, host="127.0.0.1", port=8765):
    out_root = os.path.realpath(cfg["global"]["output_dir"])
    html = open(os.path.join(os.path.dirname(__file__), "webui.html"), encoding="utf-8").read()
    threading.Thread(target=_worker, args=(base, cfg), daemon=True).start()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            b = body if isinstance(body, bytes) else (json.dumps(body) if ctype == "application/json" else body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                return self._send(200, html, "text/html; charset=utf-8")
            if path == "/api/options":
                return self._send(200, {
                    "profiles": {k: {"name": v.get("display_name", k), "voice": v["voice"].get("voice"),
                                     "speed": v["voice"].get("speed", 1.0)}
                                 for k, v in cfg["profiles"].items() if v.get("enabled", True) is not False},
                    "formats": list(jobs.FORMATS), "quality": list(jobs.QUALITY), "voices": jobs.VOICES})
            if path == "/icon.png":
                with open(os.path.join(base, "assets", "icon.png"), "rb") as fh:
                    return self._send(200, fh.read(), "image/png")
            if path == "/api/version":
                return self._send(200, updater.version(base))
            if path == "/api/jobs":
                return self._send(200, [{k: v for k, v in JOBS[j].items() if k != "params"} | {
                    "title": JOBS[j]["params"]["title"], "id": j} for j in reversed(ORDER)])
            if path.startswith("/files/"):
                f = os.path.realpath(os.path.join(out_root, unquote(path[7:])))
                if not f.startswith(out_root + os.sep) or not os.path.isfile(f):
                    return self._send(404, {"error": "nicht gefunden"})
                with open(f, "rb") as fh:
                    return self._send(200, fh.read(), "video/mp4" if f.endswith(".mp4") else "text/plain; charset=utf-8")
            return self._send(404, {"error": "nicht gefunden"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            path = urlparse(self.path).path
            try:
                if path == "/api/story":
                    parts = int(data["parts"]) if str(data.get("parts", "1")).isdigit() else 1
                    if not os.environ.get("ANTHROPIC_API_KEY"):
                        raise RuntimeError("Für „KI schreibt Story“ fehlt der Anthropic-API-Schlüssel (siehe README). "
                                           "Eigenen Text kannst du trotzdem rendern.")
                    title, body = storygen.write_story(data["prompt"], float(data["part_seconds"]) * parts, parts,
                                                       channel=cfg["profiles"][data["profile"]].get("display_name", ""))
                    return self._send(200, {"title": title, "body": body})
                if path == "/api/update":
                    if any(JOBS[j]["status"] in ("wartet", "läuft") for j in ORDER):
                        return self._send(409, {"error": "Es läuft noch ein Video. Bitte erst warten."})
                    res = updater.update(base)
                    if res.get("restart"):
                        threading.Timer(1.0, updater.restart).start()
                    return self._send(200, res)
                if path == "/api/render":
                    title, body = storygen.parse_own_text(data["story"])
                    jid = uuid.uuid4().hex[:8]
                    JOBS[jid] = {"status": "wartet", "log": [], "outputs": [], "created": time.time(),
                                 "params": {**data, "title": title, "body": body}}
                    ORDER.append(jid)
                    Q.put(jid)
                    return self._send(200, {"id": jid})
            except Exception as e:
                return self._send(400, {"error": str(e)})
            return self._send(404, {"error": "nicht gefunden"})

    print(f"Oberfläche läuft: http://{host}:{port}  (Strg+C beendet)")
    ThreadingHTTPServer((host, port), H).serve_forever()
