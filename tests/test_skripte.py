"""python -m unittest tests.test_skripte   (ohne echtes Modell, mit nachgebautem Ollama)"""
import json
import os
import tempfile
import threading
import time
from types import SimpleNamespace
from unittest import mock

import factory
from rvf import llm, presets, scheduler, skripte
from tests.test_text import Base, FakeOllama, auto_reply

CFG = factory.load_cfg(os.path.join(factory.BASE, "config.yaml"))
ORDER = {"count": 3, "presets": ["tifu"], "language": "de", "length": "1x30"}


def reply(d):
    if "topics" in ((d.get("format") or {}).get("properties") or {}):
        n = sum(c[0] == "/api/chat" for c in FakeOllama.calls)
        return json.dumps({"topics": [f"Neues Thema {n}-{i}" for i in range(12)]})
    if d.get("format"):
        return auto_reply(d)
    return "Ein Titel\n\n" + "Ich war dabei und es war laut. " * 9


class Skripte(Base):
    def setUp(self):
        super().setUp()
        FakeOllama.reply = staticmethod(reply)
        self.base, self.jobs = tempfile.mkdtemp(dir=self.tmp.name), []
        self.s = self.store()

    def store(self, **kw):
        s = skripte.Store(self.base, CFG, wait=0.02, **kw)
        s.submit = lambda p: (self.jobs.append(p), s.used(p))
        return s

    def until(self, check, sec=20):
        end = time.time() + sec
        while not check():
            self.assertLess(time.time(), end, "dauert zu lange")
            time.sleep(0.02)

    def write(self, **d):
        self.s.order({**ORDER, **d})
        self.until(lambda: not self.s.active())
        return self.s.view()["items"]

    def test_one_click_writes_many_different_texts(self):
        items = self.write(count=5, presets=[])
        self.assertEqual([i["status"] for i in items], ["fertig"] * 5)
        self.assertEqual(len({i["preset"] for i in items}), 5)               # bunt gemischt
        self.assertTrue(all(i["title"] and i["body"] and i["topic"] and i["took"] is not None for i in items))
        self.assertEqual(items[0]["params"]["part_seconds"], 30)
        again = self.store().view()                                           # überlebt einen Neustart
        self.assertEqual((len(again["items"]), again["halted"]), (5, ""))
        self.assertNotIn("items", self.s.view(self.s.rev))

    def test_topics_never_repeat_and_new_ones_are_invented(self):
        n = len(presets.get(self.base, "tifu")["topics"])
        topics = [i["topic"] for i in self.write(count=n + 14)]
        self.assertEqual(len(set(topics)), n + 14)
        self.assertEqual(sum(t.startswith("Neues Thema") for t in topics), 14)
        asked = [c[1] for c in FakeOllama.calls if "topics" in ((c[1].get("format") or {}).get("properties") or {})]
        self.assertEqual(len(asked), 2)                                      # zwölf auf einmal, nicht einzeln
        wish = self.write(count=2, wish="Weihnachten")[-2:]
        self.assertTrue(all(i["topic"].startswith("Neues Thema") for i in wish))
        self.assertIn("Weihnachten", FakeOllama.calls[-1][1]["messages"][1]["content"] + str([c[1] for c in FakeOllama.calls]))

    def test_waits_for_videos_only_when_local(self):
        why = ["Wartet, bis die Videos fertig sind"]
        self.s.busy = lambda: why[0]
        self.s.order(ORDER)
        self.until(lambda: (self.s.view()["running"] or {}).get("label") == why[0])
        self.assertEqual([c for c in FakeOllama.calls if c[0] == "/api/chat"], [])
        why[0] = ""
        self.until(lambda: not self.s.active())
        t = skripte._Task(self.s, local=False)
        why[0] = "belegt"
        t.pause()                                                            # Claude braucht die Grafikkarte nicht

    def test_halt_resume_drop(self):
        gate = threading.Event()
        FakeOllama.reply = staticmethod(lambda d: (gate.wait(10), reply(d))[1])
        self.s.order(ORDER)
        self.until(lambda: self.s.view()["running"] and any(c[0] == "/api/chat" for c in FakeOllama.calls))
        self.s.halt()
        gate.set()
        self.until(lambda: not self.s.view()["running"])
        self.assertEqual((self.s.view()["waiting"], self.s.view()["halted"]), (3, "Angehalten."))
        self.assertEqual(self.store().view()["waiting"], 3)
        self.s.resume()
        self.until(lambda: len(self.s.view()["items"]) == 3)
        self.s.busy = lambda: "belegt"
        self.s.order(ORDER)
        self.s.drop()
        self.until(lambda: not self.s.view()["running"])
        self.assertEqual((self.s.view()["waiting"], len(self.s.view()["items"])), (0, 3))

    def test_restart_keeps_open_texts_but_asks_first(self):
        self.s.busy = lambda: "belegt"
        self.s.order(ORDER)
        self.until(lambda: self.s.view()["running"])
        v = self.store().view()
        self.assertEqual((v["waiting"], v["halted"]), (3, "AI Clips wurde zwischendurch beendet."))
        self.s.drop()

    def test_errors(self):
        for bad in ({"count": 0}, {"count": 51}, {"presets": ["gibtsnicht"]}, {"language": "xx"}, {"length": "9x9"}, {"provider": "gpt"}):
            with self.assertRaises(skripte.SkriptError):
                self.s.order({**ORDER, **bad})
        with self.assertRaisesRegex(skripte.SkriptError, "Schlüssel"):      # Claude ohne Schlüssel
            self.s.order({**ORDER, "provider": "claude"})
        FakeOllama.reply = staticmethod(lambda d: "nur eine Zeile" if not d.get("format") else auto_reply(d))
        self.s.order({**ORDER, "count": 5})
        self.until(lambda: self.s.view()["halted"])
        v = self.s.view()
        self.assertEqual(([i["status"] for i in v["items"]], v["waiting"]), (["Fehler"] * 3, 2))     # nicht alle durchprobieren
        FakeOllama.reply = staticmethod(reply)
        self.s.retry(v["items"][0]["id"])
        self.until(lambda: not self.s.active())
        self.assertEqual(sorted(i["status"] for i in self.s.view()["items"]), ["Fehler"] * 2 + ["fertig"] * 3)

    def test_model_gone_halts(self):
        self.s.order(ORDER)
        with mock.patch.object(presets, "job", side_effect=llm.Unavailable("Modell ist aus.")):
            self.until(lambda: self.s.view()["halted"] or not self.s.active())
        self.assertEqual(self.s.view()["halted"], "Modell ist aus.")

    def test_edit_video_delete(self):
        a, b, c = self.write()
        with self.assertRaises(skripte.SkriptError):
            self.s.edit(a["id"], "", "Text")
        self.s.edit(a["id"], "Neuer Titel", "Kurz.")
        self.s.videos([a["id"], b["id"]], "stick", lambda p: p)
        self.assertEqual(self.jobs[0]["story"], "Neuer Titel\nKurz.")
        self.assertEqual((self.jobs[0]["parts"], self.jobs[1]["parts"], self.jobs[1]["visual"]), ("auto", "1", "stick"))
        self.assertEqual([i["videos"] for i in self.s.view()["items"]], [1, 1, 0])

        def check(p):
            raise RuntimeError("Stimme fehlt")
        with self.assertRaises(RuntimeError):
            self.s.videos([c["id"]], "", check)
        self.assertEqual(len(self.jobs), 2)
        self.s.delete([a["id"], b["id"]])
        self.assertEqual([i["id"] for i in self.s.view()["items"]], [c["id"]])

    def test_provider_only_for_this_thread_and_costs(self):
        seen = []
        with llm.use("claude") as spent:
            t = threading.Thread(target=lambda: seen.append(llm.settings()["provider"]))
            t.start()
            t.join()
            seen.append(llm.settings()["provider"])
            usage = SimpleNamespace(input_tokens=1000, output_tokens=2000)
            stream = mock.MagicMock()
            stream.__enter__.return_value.get_final_message.return_value = SimpleNamespace(
                usage=usage, stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Hallo")])
            os.environ["ANTHROPIC_API_KEY"] = "sk-test"
            with mock.patch("anthropic.Anthropic") as a:
                a.return_value.beta.messages.stream.return_value = stream
                self.assertEqual(llm.chat("s", "u"), "Hallo")
        self.assertEqual((seen, llm.settings()["provider"]), (["local", "claude"], "local"))
        self.assertAlmostEqual(llm.cost(spent), 0.044)
        self.assertEqual(llm.cost([("unbekannt", 5, 5)]), 0)

    def test_planned_video_goes_first(self):
        t = [scheduler.ts(scheduler.dt.datetime(2026, 12, 23, 20))]
        p = scheduler.Scheduler(os.path.join(self.base, "planer.json"), {"a": {"title": "T", "body": "Wort " * 50, "lang": "de", "profile": "tifu"}},
                                submit=lambda p: "j", now=lambda: t[0])
        self.assertFalse(p.turn())
        p.save({"at": "2026-12-23T21:00", "source": {"kind": "library", "language": "de"}})
        self.assertFalse(p.turn())
        t[0] += 3660
        self.assertTrue(p.turn())
        p.set({"paused": True})
        self.assertFalse(p.turn())
