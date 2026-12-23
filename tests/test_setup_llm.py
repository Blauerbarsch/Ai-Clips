"""Einrichtung des Sprachmodells: Erkennen, Laden, Starten und Beenden. Ohne echtes Ollama und ohne Internet."""
import hashlib
import io
import json
import os
import socket
import sys
import tarfile
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from rvf import llm, ollama_service, setup, setup_llm

# Nachgebautes „ollama serve“: kennt /api/tags und /api/pull
FAKE = """#!%s
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
models = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, *rows):
        self.send_response(200); self.end_headers()
        for r in rows: self.wfile.write((json.dumps(r) + "\\n").encode())
    def do_GET(self): self.out({"models": [{"name": m} for m in models if self.path == "/api/tags"]})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        models.append(d["model"])
        self.out({"status": "pulling manifest"}, {"status": "x", "digest": "a", "total": 100, "completed": 50},
                 {"status": "x", "digest": "a", "total": 100, "completed": 100}, {"status": "success"})
assert sys.argv[1] == "serve"
HTTPServer(("127.0.0.1", int(os.environ["FAKE_PORT"])), H).serve_forever()
"""


class Task(setup.Task):
    def __init__(self):
        super().__init__(["llm"])


class SetupLLM(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.gpu = {"total_gb": 16.0, "free_gb": 15.0, "users": []}
        for p in (mock.patch.object(llm, "SETTINGS_FILE", os.path.join(t, "llm.json")),
                  mock.patch.dict(llm.DEFAULTS, {"url": f"http://127.0.0.1:{port}"}),
                  mock.patch.object(ollama_service, "OWN", os.path.join(t, ".tools", "ollama")),
                  mock.patch.object(ollama_service, "BASE", t),
                  mock.patch.object(ollama_service, "MARKER", os.path.join(t, "marker")),
                  mock.patch.object(ollama_service, "GAME_FILE", os.path.join(t, "spiel")),
                  mock.patch.object(ollama_service, "_ctl", lambda: None),
                  mock.patch.object(ollama_service, "_watch", lambda: None),
                  mock.patch.object(ollama_service, "usual", lambda url: url == llm.DEFAULTS["url"]),
                  mock.patch.object(ollama_service.shutil, "which", lambda n: None),
                  mock.patch.object(setup_llm, "_container", lambda: ""),
                  mock.patch("rvf.comfy.gpu", lambda: self.gpu),
                  mock.patch.dict(os.environ, {"FAKE_PORT": str(port), "OLLAMA_MODELS": os.path.join(t, "models")})):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(lambda: llm.stop_service())

    def program(self):
        os.makedirs(os.path.join(ollama_service.OWN, "bin"))
        path = os.path.join(ollama_service.OWN, "bin", "ollama")
        with open(path, "w") as f:
            f.write(FAKE % sys.executable)
        os.chmod(path, 0o755)

    def check(self):
        return setup_llm.check(self.tmp.name, {})

    def test_offers_a_model_that_fits_the_gpu(self):
        for gb, model, auto in ((16.0, "gemma4:12b", True), (8.0, "gemma4:e4b-it-qat", True), (6.0, "gemma4:e2b-it-qat", True),
                                (None, "gemma4:e2b-it-qat", False)):
            self.gpu = {"total_gb": gb, "free_gb": gb, "users": []}
            a, = self.check()["actions"]
            self.assertIn(model, a["what"])
            self.assertEqual((a["auto"], a["missing"]), (auto, True))
            self.assertGreater(a["disk_mb"], a["download_mb"])

    def test_leaves_existing_ollama_alone(self):
        with mock.patch.object(ollama_service, "_ctl", lambda: ["systemctl", "--user"]):
            i = self.check()                          # Dienst eines anderen Projekts, ausgeschaltet
            self.assertEqual((i["state"], i["actions"]), ("ok", []))
            with self.assertRaises(setup.SetupError):
                setup_llm.install(Task(), self.tmp.name, {})
        with mock.patch.object(setup_llm, "_container", lambda: "ollama"):
            self.assertEqual(self.check()["actions"], [])
            with self.assertRaises(setup.SetupError):
                setup_llm.install(Task(), self.tmp.name, {})
        with mock.patch.object(setup_llm, "_host_answers", lambda: False):
            self.assertEqual(self.check()["actions"], [])
        self.assertFalse(os.path.exists(ollama_service.OWN))

    @unittest.skipIf(os.name == "nt", "Paketformat von Linux")
    def test_installs_everything_and_cleans_up(self):
        try:
            from compression import zstd
            pack = zstd.compress
        except ImportError:
            try:
                import zstandard
            except ImportError:
                self.skipTest("zstandard fehlt")
            pack = zstandard.compress
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w") as t:
            info = tarfile.TarInfo("bin/ollama")
            data = (FAKE % sys.executable).encode()
            info.size, info.mode = len(data), 0o755
            t.addfile(info, io.BytesIO(data))
        blob = pack(raw.getvalue())

        class Web(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_GET(self):
                out = blob if self.path == "/pack" else json.dumps({"assets": [{
                    "name": "ollama-linux-amd64.tar.zst", "size": len(blob), "digest": "sha256:" + hashlib.sha256(blob).hexdigest(),
                    "browser_download_url": web + "/pack"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Web)
        web = f"http://127.0.0.1:{srv.server_port}"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.gpu = {"total_gb": 8.0, "free_gb": 7.0, "users": []}
        self.assertEqual(llm.status()["state"], "offline")
        with mock.patch.object(setup_llm, "RELEASE", web + "/latest"):
            setup_llm.install(Task(), self.tmp.name, {})
        self.assertEqual(llm.settings()["model"], "gemma4:e4b-it-qat")      # Einstellung passt zum geladenen Modell
        self.assertEqual(llm.status()["state"], "ready")
        self.assertEqual(self.check()["actions"], [])
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, ".tools")), ["ollama"])
        self.assertTrue(llm.stop_service())
        self.assertEqual(llm.status()["state"], "standby")

    @unittest.skipIf(os.name == "nt", "nachgebautes Programm ist ein Skript")
    def test_only_the_model_is_missing(self):
        self.program()
        a, = self.check()["actions"]
        self.assertEqual((a["what"], a["download_mb"]), ("Modell gemma4:12b", 8000))
        place = os.path.join(self.tmp.name, "models", "manifests", "registry.ollama.ai", "library", "gemma4")
        os.makedirs(place)
        open(os.path.join(place, "12b"), "w").close()
        self.assertEqual((self.check()["state"], self.check()["actions"]), ("ok", []))

    @unittest.skipIf(os.name == "nt", "nachgebautes Programm ist ein Skript")
    def test_program_that_exits_at_once(self):
        self.program()
        with mock.patch.dict(os.environ, {"FAKE_PORT": "kaputt"}):
            self.assertFalse(ollama_service.start(lambda: False, wait=10))
        self.assertFalse(os.path.exists(ollama_service.MARKER))

    def test_never_stops_a_foreign_process(self):
        with open(ollama_service.MARKER, "w") as f:
            f.write(f"pid:{os.getpid()}")             # Nummer inzwischen von einem anderen Programm benutzt
        with mock.patch.object(ollama_service, "_kill") as kill:
            self.assertFalse(ollama_service.stop_if_ours("m"))
        kill.assert_not_called()


class Container(unittest.TestCase):
    def test_finds_ollama_in_podman(self):
        out = "web docker.io/library/nginx:latest\nkopf-ollama docker.io/ollama/ollama:latest"
        with mock.patch.object(setup_llm.shutil, "which", lambda n: "/usr/bin/" + n), \
                mock.patch.object(ollama_service, "_run", lambda c, timeout=0: (0, out)):
            self.assertEqual(setup_llm._container(), "kopf-ollama")
        with mock.patch.object(setup_llm.shutil, "which", lambda n: None):
            self.assertEqual(setup_llm._container(), "")


if __name__ == "__main__":
    unittest.main()
