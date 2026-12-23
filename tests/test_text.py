"""python -m unittest tests.test_text   (ohne echtes Modell, mit nachgebautem Ollama)"""
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from rvf import cartoon_plan, llm, lowpoly_plan, scenes, storygen, textapi, textedit

LONG = "\n\n".join(f"Paragraph {i} starts here and the dog runs away. " + "He was very fast and I was not. " * 12
                   for i in range(40))


class FakeOllama(BaseHTTPRequestHandler):
    calls, loaded, reply, models = [], set(), None, ["gemma4:12b", "head:dev"]

    def log_message(self, *a):
        pass

    def _json(self, *objs):
        self.send_response(200)
        self.end_headers()
        for o in objs:
            self.wfile.write(json.dumps(o).encode() + b"\n")

    def do_GET(self):
        self._json({"models": [{"name": m} for m in (self.models if self.path == "/api/tags" else self.loaded)]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        cls = type(self)
        cls.calls.append((self.path, d))
        if d.get("keep_alive") == 0:
            cls.loaded.discard(d["model"])
            return self._json({"done": True})
        cls.loaded.add(d["model"])
        text = cls.reply(d)
        self._json({"message": {"content": text[:5]}}, {"message": {"content": text[5:]}},
                   {"message": {"content": ""}, "done": True, "done_reason": "stop"})


def auto_reply(d):
    """Antwortet passend zum Schema; Fließtext in der verlangten Länge."""
    props = (d.get("format") or {}).get("properties")
    user = d["messages"][1]["content"]
    if not props:
        return user.split("<text>\n")[-1].split("\n</text>")[0]
    if "beats" in props:
        return json.dumps({"title": "Neuer Titel", "people_and_places": "Mia, Hof", "beats": ["a", "b"]})
    if "cut_after" in props:
        return json.dumps({"cut_after": int(user.split("Sentences:\n[")[1].split("]")[0])})
    return json.dumps({"title": "Neuer Titel"})


class Base(unittest.TestCase):
    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        FakeOllama.calls, FakeOllama.loaded, FakeOllama.reply = [], set(), staticmethod(auto_reply)
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(llm, "SETTINGS_FILE", os.path.join(self.tmp.name, "llm.json")),
                        mock.patch.dict(os.environ)]
        for p in self.patches:
            p.start()
        for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "AICLIPS_LLM_URL", "AICLIPS_LLM_MODEL"):
            os.environ.pop(k, None)
        llm._USED.clear()
        llm.save_settings({"url": f"http://127.0.0.1:{self.srv.server_port}"})

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def offline(self):
        llm.save_settings({"url": "http://127.0.0.1:1"})


class Model(Base):
    def test_states(self):
        self.assertEqual(llm.status()["state"], "ready")
        llm.save_settings({"model": "gibtsnicht"})
        self.assertEqual(llm.status()["state"], "no_model")
        self.offline()
        self.assertEqual(llm.status()["state"], "offline")
        os.environ["ANTHROPIC_API_KEY"] = "sk-x"      # ein Schlüssel allein schaltet nie auf Claude um
        self.assertEqual(llm.status()["state"], "offline")
        llm.save_settings({"provider": "claude"})
        self.assertEqual(llm.status()["state"], "ready")

    def test_unload_only_own_model(self):
        llm.chat("s", "<text>\nHallo Welt.\n</text>")
        FakeOllama.loaded.add("head:dev")
        llm.unload()
        self.assertEqual(FakeOllama.loaded, {"head:dev"})
        n = len(FakeOllama.calls)
        llm.unload()                                  # nichts geladen: Dienst nicht unnötig anfassen
        self.assertEqual(len(FakeOllama.calls), n)
        self.offline()
        llm.unload()                                  # Dienst aus: kein Fehler

    def test_json_survives_chatter_and_retries(self):
        answers = iter(["kein json", 'Klar!\n```json\n{"title": "Ok"}\n```'])
        FakeOllama.reply = staticmethod(lambda d: next(answers))
        schema = {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]}
        self.assertEqual(llm.chat_json("s", "u", schema), {"title": "Ok"})

    def test_text_waits_while_gpu_is_rendering(self):
        done = threading.Event()
        with llm.gpu_reserved():
            threading.Thread(target=lambda: (llm.chat("s", "u"), done.set()), daemon=True).start()
            self.assertFalse(done.wait(0.7))
            llm.chat("s", "u")                        # der Render selbst darf planen
        self.assertTrue(done.wait(3))


class Edit(Base):
    SRC = {"kind": "reddit", "id": "x", "url": "https://www.reddit.com/x", "subreddit": "tifu", "author": "me"}

    def test_long_text_is_complete_and_keeps_source(self):
        r = textedit.edit("rephrase", "Titel", LONG, source=self.SRC)
        self.assertEqual(r["body"].split(), LONG.split())
        self.assertEqual((r["source"], r["title"], r["language"]), (self.SRC, "Neuer Titel", "en"))
        self.assertGreater(len(FakeOllama.calls), 5)

    def test_retell_never_shows_original_to_the_writer(self):
        FakeOllama.reply = staticmethod(lambda d: "- a dog runs" if "plot notes" in d["messages"][0]["content"]
                                        and not d.get("format") else auto_reply(d))
        textedit.edit("retell", "Titel", LONG, source=self.SRC, language="de")
        later = [d for _, d in FakeOllama.calls if "You take plot notes" not in d["messages"][0]["content"]]
        self.assertTrue(later)
        self.assertFalse([d for d in later if "He was very fast" in json.dumps(d)])

    def test_clear_messages(self):
        for args, part in ((("shorten", "t", "eins zwei drei vier fünf sechs", None, "", "", "", 50), "kleinere"),
                           (("custom", "t", "eins zwei drei vier fünf sechs"), "beschreibe"),
                           (("translate", "t", "Das ist nicht der Hund und ich auch", None, "de"), "schon auf Deutsch")):
            with self.assertRaisesRegex(llm.LLMError, part):
                textedit.edit(*args)
        self.offline()
        with self.assertRaisesRegex(llm.Unavailable, "Starte Ollama"):
            textedit.edit("rephrase", "t", LONG)

    def test_split_changes_nothing(self):
        for offline in (False, True):
            if offline:
                self.offline()
            r = textedit.split("Titel", LONG, parts=4)
            self.assertEqual(len(r["parts"]), 4)
            self.assertEqual(" ".join(p["body"] for p in r["parts"]).split(), LONG.split())
            sizes = [p["words"] for p in r["parts"]]
            self.assertLess(max(sizes), 2 * min(sizes))
        self.assertEqual(len(textedit.split("T", "Eins. Zwei.", parts=9)["parts"]), 2)

    def test_long_story_is_written_in_sections(self):
        FakeOllama.reply = staticmethod(lambda d: auto_reply(d) if d.get("format") else "Ein Abschnitt.")
        t, b = storygen.write_story("idee", 600, 5, "de")
        self.assertEqual((t, b), ("Neuer Titel", "Ein Abschnitt.\n\nEin Abschnitt."))

    def test_api_job_and_cancel(self):
        gate = threading.Event()
        FakeOllama.reply = staticmethod(lambda d: gate.wait(5) and auto_reply(d))
        req = {"op": "rephrase", "title": "T", "body": LONG}
        i = textapi.handle("/api/text/start", req, {"profiles": {}})
        with self.assertRaisesRegex(llm.LLMError, "gerade noch"):
            textapi.handle("/api/text/start", req, {"profiles": {}})
        textapi.handle("/api/text/cancel", i, {})
        gate.set()
        for _ in range(50):
            if textapi.handle("/api/text/status", i, {})["status"] != "läuft":
                break
            time.sleep(0.1)
        self.assertEqual(textapi.handle("/api/text/status", i, {})["status"], "abgebrochen")
        self.assertIsNone(textapi.handle("/api/render", {}, {}))


class Plan(Base):
    S = [f"I saw him in the office number {i}." for i in range(29)]

    def covered(self, plan, n=30):
        got = [i for s in plan["scenes"] for i in range(s["first_sentence"], s["last_sentence"] + 1)]
        self.assertEqual(got, list(range(n)))

    def test_without_model_every_style_has_a_plan(self):
        self.offline()
        for fn in (cartoon_plan.plan, lowpoly_plan.plan):
            p = fn("Titel", self.S, {}, lambda m: None)
            self.assertTrue(p["fallback"])
            self.covered(p)
        self.covered(scenes.plan_scenes("Titel", self.S, "", lambda m: None))

    def test_bubble_is_cut_between_words(self):
        self.assertEqual(cartoon_plan._short("My roommate ate my birthday cake", 26), "My roommate ate my…")
        self.assertEqual(cartoon_plan._short("Nope!", 26), "Nope!")

    def test_sloppy_model_still_gives_valid_scenes(self):
        def reply(d):
            if "cast" in d["format"]["properties"]:
                return json.dumps({"cast": [{"id": "ich", "hair": "Quatsch", "color": "#fff", "accessory": "None",
                                             "facialHair": "None"}], "hot_words": []})
            if "sentences 12 to 23" in d["messages"][1]["content"]:
                return "unbrauchbar"
            a = 0 if "sentences 0 to" in d["messages"][1]["content"] else 24
            return json.dumps({"scenes": [{"first_sentence": a, "last_sentence": a + 2, "bg": "lila", "setting": "none",
                                           "actors": [{"id": "wer", "x": 9}], "word": "VIEL ZU LANGES WORT",
                                           "beat_sfx": "none"}]})
        FakeOllama.reply = staticmethod(reply)
        p = cartoon_plan.plan("Titel", self.S, {}, lambda m: None)
        self.covered(p)
        self.assertTrue(p["fallback"])                # mittlere Portion kam vom Ersatzplaner
        for s in p["scenes"]:
            self.assertIn(s["bg"], cartoon_plan.BGS)
            self.assertLessEqual(len(s["word"]), 9)
            for a in s["actors"]:
                self.assertEqual(a["id"], "ich")
                self.assertIn(a["body"], cartoon_plan.BODY_FULL if a["size"] == "full" else cartoon_plan.BODY_CLOSE)


if __name__ == "__main__":
    unittest.main()
