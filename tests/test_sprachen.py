"""python -m unittest tests.test_sprachen"""
import json
import os
import sys
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "library"))
import build  # noqa: E402
from rvf import cartoon_plan, lang, subs, textproc  # noqa: E402


class Text(unittest.TestCase):
    def test_detect(self):
        self.assertEqual(lang.detect("Mein Nachbar hat mir das Auto zerkratzt"), "de")
        self.assertEqual(lang.detect("My neighbor scratched the car"), "en")
        self.assertEqual(lang.pick("auto", "Das ist nicht mein Hund"), "de")
        self.assertEqual(lang.pick("en", "Das ist nicht mein Hund"), "en")

    def test_german_cleaning(self):
        t = textproc.clean("BIDA, weil ich (28W) z. B. am 3. Mai nicht kam? Scheiße!", lang="de")
        self.assertEqual(t, "Bin ich das A-Loch, weil ich, 28, weiblich, zum Beispiel am 3. Mai nicht kam? Mist!")
        self.assertEqual(textproc.clean("SO war es nicht mit der OP", lang="de"), "SO war es nicht mit der OP")

    def test_german_sentences(self):
        s = textproc.sentences("Am 3. Mai ging es los. „Halt!“, rief er. Ärger gab es trotzdem. „Gut.“ Über alles.")
        self.assertEqual(s, ["Am 3. Mai ging es los.", "„Halt!“, rief er.", "Ärger gab es trotzdem.", "„Gut.“", "Über alles."])

    def test_english_unchanged(self):
        t = textproc.clean("AITA for telling my SO (30M) no?", lang="en")
        self.assertEqual(t, "Am I the a-hole for telling my partner, 30, male, no?")
        self.assertEqual(textproc.sentences('He said "No." Then he left. I was 17. Then I moved.'),
                         ['He said "No."', "Then he left.", "I was 17.", "Then I moved."])

    def test_follow_line(self):
        for la in lang.LANGS:   # write_overlay blendet genau die letzten 4 Wörter aus und liest die Zahl
            words = lang.t(la, "follow", n=3).split()
            self.assertEqual((len(words), words[-1].rstrip("!")), (4, "3"))

    def test_dialogue(self):
        self.assertTrue(subs.is_dialogue("„Nein“, sagte sie"))


class Voices(unittest.TestCase):
    prof = {"voice": {"engine": "kokoro", "voice": "am_michael", "speed": 1.1, "lang": "en-us"},
            "de": {"voice": {"voice": "st_F1", "speed": 1.2}}}

    def test_profile(self):
        self.assertEqual(lang.resolve_voice(self.prof, "en")["engine"], "kokoro")
        v = lang.resolve_voice(self.prof, "de")
        self.assertEqual((v["engine"], v["lang"], v["speed"]), ("supertonic", "de", 1.2))

    def test_choice(self):
        self.assertEqual(lang.resolve_voice(self.prof, "de", "de_kerstin", 1.3)["model"], "de_DE-kerstin-medium")
        self.assertEqual(lang.resolve_voice(self.prof, "de", "am_adam")["voice"], "st_F1")   # spricht kein Deutsch

    def test_missing_german(self):
        self.assertEqual(lang.resolve_voice({"voice": self.prof["voice"]}, "de")["voice"], "de_thorsten")


class Library(unittest.TestCase):
    def test_up_to_date(self):
        with open(os.path.join(BASE, "library", "stories.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), json.loads(json.dumps(build.build())))

    def test_fallback_german(self):
        p = cartoon_plan.fallback("Mein Chef war wütend", ["Er schrie mich im Büro an.", "Ich habe gelacht."])
        self.assertIn("GRRR!", [s["word"] for s in p["scenes"]])
        self.assertIn("HA HA!", [s["word"] for s in p["scenes"]])


if __name__ == "__main__":
    unittest.main()
