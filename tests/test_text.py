"""python -m unittest tests.test_text   (ohne echtes Modell, mit nachgebautem Ollama)"""
import json
import os
import re
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from rvf import cartoon_plan, cliff, llm, ollama_service, lowpoly_plan, scenes, storygen, textapi, textedit, textproc, ton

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
        return json.dumps({"title": "Neuer Titel", "people_and_places": "Mia, Hof", **dict.fromkeys(storygen.IDEAS, "Kaktus"),
                           "beats": ["a", "b"]})
    if "escalation" in props:
        return json.dumps({**dict.fromkeys(storygen.IDEAS, "Kaktus"), "escalation": ["eins", "zwei", "drei"], "endings": ["a", "b", "c"],
                           "best_ending": 2})
    if "cut_after" in props:
        return json.dumps({"cut_after": int(user.split("Sentences:\n[")[1].split("]")[0])})
    return json.dumps({"title": "Neuer Titel"})


def side_step(d):
    """Alles außer dem eigentlichen Schreiben: Ideen, Schärfen, Korrektur."""
    return bool(d.get("format") or "proofreader" in d["messages"][0]["content"] or "first draft" in d["messages"][1]["content"])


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

    def test_tells_when_the_gpu_is_too_full(self):
        gpu = {"total_gb": 16, "users": [{"name": "Tiefenrast", "gb": 5.3}, {"name": "Ollama: gemma4:12b", "gb": 7}]}
        for size, vram, want in ((10, 10, False), (10, 7, True), (10, 0, False), (None, None, False)):
            ps = {"models": [{"name": "gemma4:12b", "size": size, "size_vram": vram}]}
            with mock.patch.object(llm, "get_json", lambda *a, **k: ps), mock.patch("rvf.comfy.gpu", lambda: gpu):
                hint = llm.slow_hint()
            self.assertEqual("Tiefenrast" in hint, want)
            self.assertNotIn("Ollama", hint)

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
        self.assertEqual((set(steps), self.befehle), ({"start"}, ["start"]))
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
                return json.dumps({"title": "Bin ich das Arschloch?", "people_and_places": "Ich", **dict.fromkeys(storygen.IDEAS, "Kaktus"), "beats": ["a", "b", "c"]})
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
        answers = iter(["Titel eins ist da\n\n" + "Worte " * 30, "Titel zwei ist da\n\n" + "Worte " * 72])
        FakeOllama.reply = staticmethod(lambda d: auto_reply(d) if side_step(d) else next(answers))
        title, body = storygen.write_story("Kaffee", 30, language="de")
        self.assertEqual((title, textproc.count_words(body)), ("Titel zwei ist da", 72))

    def test_ideas_reach_the_writer(self):
        FakeOllama.reply = staticmethod(lambda d: auto_reply(d) if d.get("format") else "Ein Titel ist da\n\n" + "Worte " * 72)
        storygen.write_story("Kaffee", 30, language="en")
        self.assertIn("- What happens: eins / zwei / drei", FakeOllama.calls[1][1]["messages"][1]["content"])
        FakeOllama.calls.clear()        # brauchbare Story auch dann, wenn das Modell keine Ideen liefert
        FakeOllama.reply = staticmethod(lambda d: "Quatsch" if d.get("format") else "Ein Titel ist da\n\n" + "Worte " * 72)
        self.assertEqual(storygen.write_story("Kaffee", 30, language="en")[0], "Ein Titel ist da")

    def test_mood_fits_the_wish(self):
        for wish in ("Kunde will Schnee zurückgeben", "Lustige Gruselgeschichte", "Ist das dein Ernst, Chef?"):
            self.assertIn(ton.HUMOR, ton.reddit(wish), wish)
        for wish in ("Unheimliche Begegnung im Wald", "Real Creepy Encounters", "eine traurige Geschichte", "bitte nicht lustig",
                     "LetsNotMeet"):
            self.assertIn(ton.SERIOUS, ton.reddit(wish), wish)

    def test_too_long_story_is_shortened(self):
        asked = []

        def reply(d):
            if side_step(d):
                return auto_reply(d)
            asked.append(d["messages"][1]["content"])
            return "Titel ist jetzt da\n\n" + "Worte " * (204 if len(asked) == 1 else 125)
        FakeOllama.reply = staticmethod(reply)
        _, body = storygen.write_story("Rache", 60, 2, "de", speed=1.0, voice="st_M1")
        self.assertEqual((len(asked), textproc.count_words(body)), (2, 125))
        self.assertIn("Worte Worte", asked[1])                       # der Entwurf geht zum Kürzen mit
        goal = int(re.search(r"it must have (\d+)", asked[1])[1])
        self.assertTrue(90 <= goal <= 150, goal)

    def test_loading_hint_goes_away_with_the_first_word(self):
        task = textapi.Task()
        task.label, steps = "Schreibe Story", []
        real = task.step
        task.step = lambda label, *a: (steps.append(label), real(label, *a))
        for loaded in (False, True):
            FakeOllama.loaded = {llm.settings()["model"]} if loaded else set()
            llm.chat("s", "<text>\nHallo.\n</text>", **storygen.hooks(task))
        self.assertTrue(steps[0].startswith(llm.START + ", noch etwa"), steps)
        self.assertEqual(steps[1:], ["Schreibe Story"])     # beim zweiten Mal ist das Modell schon da

    def test_start_shows_a_countdown(self):
        FakeOllama.loaded, seen = set(), []
        FakeOllama.reply = staticmethod(lambda d: time.sleep(2.5) or auto_reply(d))
        with mock.patch.dict(llm._EXPECT, warm=100):
            llm.chat("s", "<text>\nHallo.\n</text>", on_start=lambda: seen.append((llm.start_label(), llm.start_part())),
                     on_ready=lambda: seen.append(("bereit", 1)))
            self.assertLess(llm._EXPECT["warm"], 10)         # gemessen für das nächste Mal
        self.assertGreaterEqual(len(seen), 3)
        self.assertEqual(seen[-1], ("bereit", 1))            # danach überschreibt nichts mehr die Anzeige
        self.assertEqual(seen, sorted(seen, key=lambda x: x[1]))
        self.assertIsNone(llm._START["since"])

    def test_title_is_not_told_twice(self):
        t = "Bin ich das Arschloch, weil ich ging?"
        self.assertEqual(storygen.without_title(t, f"„{t}“ Ich bin 26.\n\nMehr."), "Ich bin 26.\n\nMehr.")
        for body in ("Ich bin 26. Mehr.", t, "Bin ich das Arschloch? Ja."):
            self.assertEqual(storygen.without_title(t, body), body)

    def test_length_fits_the_voice(self):
        self.assertAlmostEqual(storygen.words_per_second("de", 1.0, "st_M1"), 2.7, 1)
        self.assertGreater(storygen.words_per_second("de", 1.0, "de_thorsten"), 3)        # Piper spricht schneller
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

    HEAD = {"kind": "story", "topic": "office", "cast": [{"id": "ich", "hair": "Quatsch", "color": "#fff", "accessory": "None", "facialHair": "None"},
                     {"id": "anna", "hair": "Bun", "color": "#ffd54f", "accessory": "None", "facialHair": "None"}], "hot_words": []}

    def test_lines_become_complete_scenes(self):
        asked, seen = [], []

        def reply(d):
            if d.get("format"):
                return json.dumps(self.HEAD)
            ids = [int(i) for i in re.findall(r"(?m)^\[(\d+)\]", d["messages"][1]["content"].split("these sentences:")[1])]
            asked.append(ids)
            return "Klar:\n" + "\n".join(f'{i} | kitchen | ich Smile>rage shake + anna Cheeky | cake "MEINER" | MAMPF! | anna: Lecker! | '
                                         "steam boom" for i in ids if i != 7 or len(ids) == 1)
        FakeOllama.reply = staticmethod(reply)
        p = cartoon_plan.plan("Titel", self.S, {}, lambda m: None, progress=lambda label, part: seen.append((label, part)))
        self.covered(p)
        self.assertNotIn("fallback", p)
        self.assertEqual(asked[1], [7])                # vergessene Zeile einmal nachgefragt
        self.assertEqual([c["color"] for c in p["cast"].values()], ["#ffd54f", "#69f0ae"])
        s = p["scenes"][6]
        self.assertEqual((s["setting"], s["item"], s["item_label"], s["word"], s["bubble"], s["bubble_actor"], s["particles"],
                          s["beat_sfx"]), ("kitchen", "cake", "MEINER", "MAMPF!", "Lecker!", "anna", "steam", "boom"))
        self.assertEqual([(a["id"], a["face"], a["face2"], a["anim2"]) for a in s["actors"]],
                         [("ich", "Smile", "Rage", "shake"), ("anna", "Cheeky", "none", "none")])
        self.assertIn(f"Szenenplan: Satz 20 von {len(self.S) + 1}", [l for l, _ in seen])
        self.assertEqual([x for _, x in seen], sorted(x for _, x in seen))     # der Balken läuft nie zurück

    def test_sloppy_model_still_gives_valid_scenes(self):
        def reply(d):
            if d.get("format"):
                return json.dumps(self.HEAD)
            return "unbrauchbar" if "[21]" in d["messages"][1]["content"].split("these sentences:")[1] else \
                "\n".join(f"{i} | lila | wer Quatsch | drache | VIEL ZU LANGES WORT | - | -" for i in range(1, 21))
        FakeOllama.reply = staticmethod(reply)
        p = cartoon_plan.plan("Titel", self.S, {}, lambda m: None)
        self.covered(p)
        self.assertTrue(p["fallback"])                # die zweite Portion kam vom Ersatzplaner
        for s in p["scenes"]:
            self.assertIn(s["bg"], cartoon_plan.BGS)
            self.assertLessEqual(len(s["word"]), 9)
            for a in s["actors"]:
                self.assertIn(a["id"], ("ich", "anna"))
                self.assertIn(a["body"], cartoon_plan.BODY_FULL if a["size"] == "full" else cartoon_plan.BODY_CLOSE)



class Cliffhanger(Base):
    S = ["Ich kam nach Hause.", "Alles war ruhig.", "Der Hund schlief.", "Da lag ein Zettel.", "Wer hatte ihn geschrieben?",
         "Es war meine Schwester.", "Wir lachten.", "Dann aßen wir.", "Es war schön.", "Ende gut."]

    def test_cut_near_the_middle_at_the_open_question(self):
        self.assertEqual(cliff.split([5] * 10, self.S, 2)[0][-1], 4)
        self.assertEqual(cliff.split([5] * 10, self.S, 2, [5])[0][-1], 5)        # das Modell hat Vorrang
        self.assertEqual(cliff.split([5] * 10, self.S, 2, [9])[0][-1], 4)        # aber nicht weit weg vom Gleichmaß
        for n in range(1, 11):
            parts = cliff.split([5] * 10, self.S, n)
            self.assertEqual((len(parts), sum(parts, [])), (n, list(range(10))))
            self.assertTrue(all(parts))

    def test_no_part_gets_longer_than_allowed(self):
        for p in cliff.split([5] * 10, self.S, 2, [5], max_s=25):
            self.assertLessEqual(len(p), 5)

    def test_model_chooses_and_may_fail(self):
        FakeOllama.reply = staticmethod(lambda d: '{"cut_after": 3}')
        self.assertEqual(cliff.choose(self.S, 2, lambda m: None), [3])
        FakeOllama.reply = staticmethod(lambda d: '{"cut_after": 0}')
        self.assertEqual(cliff.choose(self.S, 2, lambda m: None), [])

    def test_every_episode_but_the_last_is_written_with_a_cliffhanger(self):
        asked = []

        def reply(d):
            if d.get("format"):
                return json.dumps({"title": "Ein Titel für alle", "people_and_places": "Ich", **dict.fromkeys(storygen.IDEAS, "Kaktus"), "beats": ["a", "b", "c"]})
            u = d["messages"][1]["content"]
            if "first draft of the section" in u:
                return auto_reply(d)
            if "Now write ONLY" in u:
                asked.append((("End it on a cliffhanger" in u.split("Now write ONLY")[1]), int(re.search(r"about (\d+) words", u.split("Now write ONLY")[1])[1])))
                return "wort " * (asked[-1][1] - 1) + "Ende."
            return auto_reply(d)
        FakeOllama.reply = staticmethod(reply)
        for wish, epilogue in (("Kaffee", False), ("aita mit edit und update", True)):
            asked.clear()
            storygen.write_story(wish, 180, 3, "de")
            self.assertEqual([c for c, _ in asked], [True, True, False] + [False] * epilogue)
            each = sum(w for _, w in asked) / 3
            self.assertAlmostEqual(asked[0][1], each, delta=5)       # Part und Abschnitt enden zusammen
            self.assertAlmostEqual(asked[1][1], each, delta=5)

    def test_what_if_is_written_from_facts_and_people(self):
        asked = []

        def reply(d):
            u = d["messages"][1]["content"]
            if d.get("format"):
                return json.dumps({"facts": ["f1", "f2", "f3"], "locals": "Björn", "conflict": "k", "escalation": ["e1", "e2", "e3"],
                                   "endings": ["x", "Türstopper", "z"], "best_ending": 2, "opening_line": "o", "title": "Was wäre, wenn?"})
            if "Now write ONLY" in u and "first draft" not in u:
                asked.append(u.split("Now write ONLY")[1])
                self.assertIn("- Facts: f1 / f2 / f3", u)
                return "wort " * 150 + "Ende."
            return auto_reply(d)
        FakeOllama.reply = staticmethod(reply)
        title, _ = storygen.write_story("Kompass", 120, 2, "de", kind="whatif")
        self.assertEqual((title, len(asked)), ("Was wäre, wenn?", 2))
        self.assertTrue("e1" in asked[0] and "cliffhanger" in asked[0] and "Türstopper" not in asked[0])
        self.assertTrue("e3" in asked[1] and "Türstopper" in asked[1] and "e1" not in asked[1])


if __name__ == "__main__":
    unittest.main()
