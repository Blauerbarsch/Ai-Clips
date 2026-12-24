"""python -m unittest tests.test_text   (ohne echtes Modell, mit nachgebautem Ollama)"""
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from rvf import cartoon_plan, llm, ollama_service, lowpoly_plan, scenes, storygen, textapi, textedit, textproc

ollama_service_blocked = ollama_service.blocked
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


class Service(Base):
    """Start und Stopp mit nachgebautem systemctl. „laeuft“ ist die InvocationID des laufenden Dienstes."""

    def setUp(self):
        super().setUp()
        self.laeuft, self.befehle, self.n, self.nachbar = "", [], 0, "inactive"
        self.spiel = os.path.join(self.tmp.name, "spielmodus")
        for name, val in (("GAME_FILE", self.spiel), ("MARKER", os.path.join(self.tmp.name, "marker")), ("_run", self.systemctl),
                          ("_watch", lambda: None), ("_ctl", lambda: ["systemctl"]), ("can_start", lambda url: True),
                          ("blocked", lambda: "")):
            p = mock.patch.object(ollama_service, name, val)
            p.start()
            self.patches.append(p)
        real_probe, real_get = llm._probe, llm.get_json
        url = llm.settings()["url"]
        for name, fn in (("_probe", lambda s: real_probe(s) if self.laeuft else None),
                         ("get_json", lambda u, **k: real_get(u.replace("http://127.0.0.1:11434", url), **k))):
            p = mock.patch.object(llm, name, fn)
            p.start()
            self.patches.append(p)

    def systemctl(self, cmd, timeout=15):
        if "show" in cmd:
            return 0, f"ActiveState={'active' if self.laeuft else 'inactive'}\nInvocationID={self.laeuft}\nRequiredBy=\nBoundBy="
        if "is-active" in cmd:
            return 0, self.nachbar
        self.befehle.append(cmd[1])
        if cmd[1] == "start":
            self.n += 1
            self.laeuft = f"lauf{self.n}"
        if cmd[1] == "stop":
            self.laeuft = ""
        return 0, ""

    def test_starts_when_needed_and_stops_again(self):
        self.assertEqual(llm.status()["state"], "standby")
        steps = []
        llm.chat("s", "<text>\nHallo.\n</text>", on_start=lambda: steps.append("start"))
        self.assertEqual((steps, self.befehle), (["start"], ["start"]))
        FakeOllama.loaded.clear()
        self.assertTrue(llm.stop_service())
        self.assertEqual(self.befehle, ["start", "stop"])
        self.assertFalse(llm.stop_service())

    def test_never_stops_what_it_did_not_start(self):
        self.laeuft = "vonHand"
        llm.chat("s", "u")
        FakeOllama.loaded.clear()
        self.assertFalse(llm.stop_service())
        self.laeuft = ""
        llm.chat("s", "u")
        FakeOllama.loaded.clear()
        self.laeuft = "zentrale"                      # inzwischen hat die Zentrale neu gestartet
        self.assertFalse(llm.stop_service())
        self.assertEqual(self.befehle, ["start"])

    def test_does_not_stop_while_others_use_it(self):
        llm.chat("s", "u")
        FakeOllama.loaded = {"head:dev"}
        self.assertFalse(llm.stop_service())
        with mock.patch.object(ollama_service, "_expires", lambda t: time.time() + 1800):   # fremdes keep_alive
            FakeOllama.loaded = {"gemma4:12b"}
            self.assertFalse(llm.stop_service())
        with mock.patch.object(ollama_service, "_expires", lambda t: time.time() + 299):
            self.assertTrue(llm.stop_service())
        self.assertAlmostEqual(ollama_service._expires("2026-12-23T19:02:04.405221241Z"),
                               ollama_service._expires("2026-12-23T20:02:04+01:00"))

    def test_neighbour_services_keep_it_running(self):
        llm.chat("s", "u")
        FakeOllama.loaded.clear()
        self.nachbar = "active"
        self.assertFalse(llm.stop_service())
        self.nachbar = "inactive"
        self.assertTrue(llm.stop_service())

    def test_game_mode(self):
        llm.chat("s", "u")
        FakeOllama.loaded.clear()
        open(self.spiel, "w").close()                 # Spiel startet, Spielmodus stoppt Ollama
        self.laeuft = ""
        self.assertIn("Spielmodus", llm.status()["message"])
        self.assertFalse(llm.stop_service())
        self.assertIn("Spielmodus", ollama_service_blocked())
        os.remove(self.spiel)                         # Spiel zu Ende, Spielmodus startet Ollama wieder
        self.laeuft = "nachDemSpiel"
        self.assertTrue(llm.stop_service())
        self.assertEqual(self.befehle, ["start", "stop"])

    def test_does_not_start_when_the_gpu_is_busy(self):
        gpu = {"free_gb": 3.2, "total_gb": 16.0, "users": [{"name": "Spiel.exe", "gb": 12}]}
        with mock.patch("rvf.comfy.gpu", lambda: gpu):
            self.assertIn("Spiel.exe", ollama_service_blocked())
        with mock.patch("rvf.comfy.gpu", lambda: {"free_gb": None, "users": []}):
            self.assertEqual(ollama_service_blocked(), "")
        with mock.patch.object(ollama_service, "blocked", lambda: "belegt"):
            with self.assertRaisesRegex(llm.Unavailable, "belegt"):
                llm.chat("s", "u")
        self.assertEqual(self.befehle, [])

    def test_start_fails_with_help(self):
        self.systemctl = None
        with mock.patch.object(ollama_service, "_run", lambda c, timeout=0: (1, "nein")):
            with self.assertRaisesRegex(llm.Unavailable, "von Hand"):
                llm.chat("s", "u")


class Wish(Base):
    def test_length_from_wish(self):
        for text, want in (("fiktiver r/aita beitrag. mit edit usw. genug für 3 parts, also ca 3minuten", (3, 60, True)),
                           ("Mein Chef gab mir 5 Minuten zum Packen", (1, 60, False)),
                           ("story über einen Hund, 2 Minuten lang", (2, 60, True)), ("drei Teile bitte", (3, 60, True)),
                           ("Video ca. 90 Sekunden, Zugfahrt", (2, 45, True)), ("10 min", (10, 60, True)),
                           ("8 minuten video in 2 teilen", (3, 160, True))):
            self.assertEqual(storygen.read_wish(text), want, text)

    def test_edit_and_update_are_written_and_spoken(self):
        def reply(d):
            u = d["messages"][1]["content"]
            if d.get("format"):
                return json.dumps({"title": "Bin ich das Arschloch?", "people_and_places": "Ich", "beats": ["a", "b", "c"]})
            return "Edit - sie rief an. " + "wort " * 60 + "\n\nDanach zog sie aus." if "added to the post later" in u \
                else "wort " * 115 + "Ende."
        FakeOllama.reply = staticmethod(reply)
        i = textapi.handle("/api/text/start", {"op": "write", "prompt": "aita mit edit, 3 parts", "parts": "auto",
                                               "part_seconds": "60", "language": "de"}, {"profiles": {}})
        for _ in range(80):
            v = textapi.handle("/api/text/status", i, {})
            if v["status"] != "läuft":
                break
            time.sleep(0.1)
        r = v["result"]
        self.assertEqual((r["parts"], r["part_seconds"]), (3, 60))
        self.assertIn("\n\nEDIT: sie rief an.", r["body"])
        self.assertIn("\n\nUPDATE: Danach zog sie aus.", r["body"])
        spoken = textproc.clean(r["body"], lang="de")
        self.assertIn("Edit: sie rief an.", spoken)
        self.assertIn("Update: Danach", spoken)

    def test_title_is_one_short_sentence(self):
        short = lambda t, b="Mehr.": storygen.short_title(storygen.NullJob(), t, b, "de")     # noqa: E731
        self.assertEqual(short("Mein Kollege ist ein menschlicher Staubsauger. Er nimmt jeden Morgen meine Tasse."),
                         ("Mein Kollege ist ein menschlicher Staubsauger", "Er nimmt jeden Morgen meine Tasse. Mehr."))
        for t in ("Mein Chef Dr. Müller klaut Kaffee", "Bin ich das Arschloch, weil ich ging?"):
            self.assertEqual(short(t), (t, "Mehr."))
        FakeOllama.reply = staticmethod(lambda d: "Ein kurzer Titel über Kaffee.")
        self.assertEqual(short("sehr lang " * 20)[0], "Ein kurzer Titel über Kaffee")

    def test_short_story_gets_a_second_try(self):
        answers = iter(["Titel eins ist da\n\n" + "wort " * 40, "Titel zwei ist da\n\n" + "wort " * 100])
        FakeOllama.reply = staticmethod(lambda d: next(answers) if "proofreader" not in d["messages"][0]["content"]
                                        else auto_reply(d))
        title, body = storygen.write_story("Kaffee", 30, language="de")
        self.assertEqual((title, textproc.count_words(body)), ("Titel zwei ist da", 100))

    def test_loading_hint_goes_away_with_the_first_word(self):
        task = textapi.Task()
        task.label, steps = "Schreibe Story", []
        real = task.step
        task.step = lambda label, *a: (steps.append(label), real(label, *a))
        for loaded in (False, True):
            FakeOllama.loaded = {llm.settings()["model"]} if loaded else set()
            llm.chat("s", "<text>\nHallo.\n</text>", **storygen.hooks(task))
        self.assertEqual(steps, [llm.START, "Schreibe Story"])     # beim zweiten Mal ist das Modell schon da

    def test_title_is_not_told_twice(self):
        t = "Bin ich das Arschloch, weil ich ging?"
        self.assertEqual(storygen.without_title(t, f"„{t}“ Ich bin 26.\n\nMehr."), "Ich bin 26.\n\nMehr.")
        for body in ("Ich bin 26. Mehr.", t, "Bin ich das Arschloch? Ja."):
            self.assertEqual(storygen.without_title(t, body), body)

    def test_length_fits_the_voice(self):
        self.assertAlmostEqual(storygen.words_per_second("de", 1.2), 3.78, 1)     # deutsche Stimmen sprechen schneller
        self.assertEqual(storygen.words_per_second("en", 1.35), 2.7)

    def test_proofreading_repairs_or_keeps(self):
        self.assertEqual(storygen.latin("aufgelau\u0434\u0435n, Привет", "de"), "aufgelauden, Привет")
        good = "Sie ist aus allen Wolken gefallen.\n\nEDIT: Danke euch allen."
        for answer, want in ((good, good), ("Zu kurz.", None), (good.replace("EDIT: ", ""), None)):
            FakeOllama.reply = staticmethod(lambda d: answer)
            old = "Sie ist aus alle Wolken gefallt.\n\nEDIT: Danke euch allen."
            self.assertEqual(storygen.proofread(storygen.NullJob(), old, "de"), want or old)

    def test_supertonic_gets_only_known_characters(self):
        from rvf import tts
        import numpy as np
        said = []

        class Fake:
            sample_rate = tts.SR
            model = type("M", (), {"text_processor": type("P", (), {
                "validate_text": staticmethod(lambda t: (False, [c for c in set(t) if c in "„“☃"]))})})
            get_voice_style = staticmethod(lambda voice_name: voice_name)

            def synthesize(self, text, **k):
                said.append(text)
                return np.zeros(10), 0
        e = tts.SupertonicTTS.__new__(tts.SupertonicTTS)
        e.tts, e.styles = Fake(), {}
        e.synth("Er sagte: „Nein“ ☃", {"style": "M4"})
        e.synth("☃", {"style": "M4"})                 # nur Unbekanntes: kurze Pause statt Absturz
        self.assertEqual(said, ['Er sagte: "Nein"'])

    def test_only_thank_you_edits_are_dropped(self):
        t = textproc.clean("Text.\n\nEDIT: Thanks for the gold!\n\nEdit 2: She called me and cried.", lang="en")
        self.assertEqual(t, "Text.\n\nEdit 2: She called me and cried.")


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
        with self.assertRaisesRegex(llm.Unavailable, "antwortet nicht"):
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
