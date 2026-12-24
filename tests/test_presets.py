"""python -m unittest tests.test_presets   (ohne echtes Modell, mit nachgebautem Ollama)"""
import json
import os
import tempfile
import unittest

import factory
from rvf import cartoon_plan, jobs, lang, llm, presets, storygen, styles
from tests.test_text import Base, FakeOllama

CFG = factory.load_cfg(os.path.join(factory.BASE, "config.yaml"))
OWN = {"name": "WG", "profile": "tifu", "lang": "en", "visual": "stick", "parts": "2", "part_seconds": "45", "topics": "Abwasch\n\nMiete\n", "voice": "de_kerstin", "speed": 1.3}


def reply(d):
    if "beats" in ((d.get("format") or {}).get("properties") or {}):
        return json.dumps({"title": "BIDA, weil ich lache?", "people_and_places": "Mia", **dict.fromkeys(storygen.IDEAS, "Kaktus"), "beats": ["a", "b", "c"]})
    return "BIDA, weil ich lache?\n\nIch war dabei. Es war laut."


class Presets(Base):
    def setUp(self):
        super().setUp()
        self.base = tempfile.mkdtemp(dir=self.tmp.name)
        FakeOllama.reply = staticmethod(reply)

    def test_builtin_are_valid(self):
        ids = [p["id"] for p in presets.BUILTIN]
        self.assertEqual(len(ids), len(set(ids)))
        for p in presets.BUILTIN:
            self.assertIn(p["profile"], CFG["profiles"])
            self.assertIn(p["visual"], styles.STYLES)
            self.assertIn(p.get("kind", "reddit"), presets.KINDS)
            self.assertGreaterEqual(len(p["topics"]), 8)
        for p in presets.catalog(self.base):
            self.assertIn(p["format"], jobs.FORMATS)
            self.assertIn(p["quality"], jobs.QUALITY)

    def test_job_fits_render(self):
        r = presets.job(self.base, CFG, "aita-edits")
        self.assertEqual((r["language"], r["profile"], r["parts"], r["part_seconds"]), ("de", "drama", "3", 60))
        self.assertTrue(r["story"].startswith("BIDA, weil ich lache?\n"))
        self.assertEqual(r["source"], {"kind": "preset", "subreddit": "BIDA", "fiction": True})
        self.assertIn("de", lang.VOICES[r["voice"]]["langs"])
        asked = [c[1]["messages"] for c in FakeOllama.calls if c[0] == "/api/chat"]
        self.assertIn("aus r/AmItheAsshole mit Edit und Update", asked[0][1]["content"])
        self.assertIn("EDIT: ", r["story"])
        self.assertTrue(r["story"].startswith("BIDA, weil ich lache?\nIch war dabei."))      # Titel nicht doppelt
        FakeOllama.calls.clear()
        r = presets.job(self.base, CFG, "waswaere-ueberleben", language="en", topic="Alles ist aus Käse")
        self.assertEqual((r["topic"], r["language"], r["source"]["subreddit"], r["source"]["fiction"]), ("Alles ist aus Käse", "en", "What if", False))
        self.assertIn("addressing the viewer", FakeOllama.calls[0][1]["messages"][0]["content"])

    def test_order_needs_no_text_and_takes_settings(self):
        o = presets.order(self.base, CFG, {"preset": "aita-edits", "topic": "Die Kiste", "language": "de",
                                           "settings": {"parts": "auto", "part_seconds": "90", "visual": "stick", "captions": False, "format": "quatsch"}})
        self.assertEqual((o["title"], o["body"], o["profile"], o["part_seconds"]), ("AITA mit Edit und Update: Die Kiste", "", "drama", 90))
        m = o["make"]
        r = presets.job(self.base, CFG, m["preset"], language=m["language"], topic=m["topic"], settings=m["settings"])
        self.assertEqual((r["topic"], r["parts"], r["part_seconds"], r["visual"], r["captions"]), ("Die Kiste", "2", 90, "stick", False))
        self.assertIn(r["format"], jobs.FORMATS)
        with self.assertRaises(RuntimeError):
            presets.order(self.base, CFG, {"preset": "gibt-es-nicht"})

    def test_random_topics_do_not_repeat(self):
        n = len(presets.get(self.base, "tifu")["topics"])
        seen = [presets.job(self.base, CFG, "tifu")["topic"] for _ in range(n * 3 // 4 + 1)]
        self.assertEqual(len(seen), len(set(seen)))

    def test_own_presets(self):
        p = presets.save(self.base, CFG, OWN)
        self.assertEqual((presets.catalog(self.base)[0]["id"], p["topics"], p["parts"]), (p["id"], ["Abwasch", "Miete"], 2))
        r = presets.job(self.base, CFG, p["id"])
        self.assertNotEqual(r["voice"], "de_kerstin")          # spricht kein Englisch
        self.assertEqual(presets.job(self.base, CFG, p["id"], language="de")["voice"], "de_kerstin")
        presets.save(self.base, CFG, {**OWN, "id": p["id"], "name": "Neu"})
        presets.save(self.base, CFG, {**OWN, "id": "tifu"})    # eingebautes ändern: eigene Kopie
        names = [x["name"] for x in presets.catalog(self.base) if x["own"]]
        self.assertEqual(sorted(names), ["Neu", "WG"])
        presets.delete(self.base, p["id"])
        with self.assertRaises(RuntimeError):
            presets.job(self.base, CFG, p["id"])
        for bad in ({"name": " "}, {"profile": "x"}, {"topics": ""}, {"parts": "viele"}):
            with self.assertRaises(RuntimeError):
                presets.save(self.base, CFG, {**OWN, **bad})

    def test_without_model(self):
        self.offline()
        with self.assertRaises(llm.LLMError):
            presets.job(self.base, CFG, "tifu")


class Story(unittest.TestCase):
    def test_title_is_cleaned(self):
        self.assertEqual(storygen._aita_de("Bin ich die Arschlose, weil ich nein sage?"), "Bin ich das Arschloch, weil ich nein sage?")
        self.assertEqual(storygen.without_title("Was wäre, wenn?", "Was wäre, wenn? Du wachst auf."), "Du wachst auf.")
        self.assertEqual(storygen.without_title("Ich ging", "Ich ging heim."), "Ich ging heim.")

    def test_simple_plan_for_past_and_you(self):
        plan = cartoon_plan.fallback("Was wäre, wenn du im Mittelalter einen Ofen bauen müsstest?",
                                     ["Du wachst in einem Dorf neben einer Burg auf.", "Du gehst auf den Markt.", "Der Bauer lacht dich aus."])
        self.assertEqual({s["setting"] for s in plan["scenes"][1:3]} - {"none"}, {"village", "market"} & {s["setting"] for s in plan["scenes"]})
        self.assertFalse(any(a["talk"] for s in plan["scenes"] for a in s["actors"]))


if __name__ == "__main__":
    unittest.main()
