"""python -m unittest tests.test_sprachen"""
import json
import os
import sys
import tempfile
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "library"))
import build  # noqa: E402
from rvf import aussprache, cartoon_plan, chinese, lang, subs, textproc, tts, vortrag  # noqa: E402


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
        for la in lang.LANGS:   # jede Sprache hat alle Texte, und die Nummer des Parts kommt genau einmal vor
            self.assertEqual(set(lang.TEXTS[la]), set(lang.TEXTS["en"]), la)
            for key in ("follow", "follow_banner", "part", "part_label"):
                text = lang.t(la, key, n=3, of=7, title="T")
                self.assertEqual((la, text.count("3"), "{" in text), (la, 1, False))

    def test_dialogue(self):
        self.assertTrue(subs.is_dialogue("„Nein“, sagte sie"))


class AllLanguages(unittest.TestCase):
    def test_detect_every_language(self):
        for la in lang.LANGS:
            self.assertEqual(lang.detect(lang.t(la, "sample")), la)

    def test_sentences_other_scripts(self):
        for text, n in (("Он ушёл. Я остался! Почему?", 3), ("他走了。我留下了！为什么？", 3), ("「帰るよ。」彼は言った。私は泣いた。", 3),
                        ("ذهب. وبقيت أنا؟ نعم.", 3), ("वह गया। मैं रुका। क्यों?", 3), ("Šel domů. Čekala 3. května.", 2),
                        ("¿Qué? ¡Nada! Él se fue.", 3), ("Ήρθε. Έφυγε.", 2)):
            self.assertEqual(len(textproc.sentences(text)), n, text)

    def test_long_chinese_is_split(self):
        text = "我昨天晚上在家里等了他很久，" * 20
        self.assertGreater(len(textproc.sentences(text)), 2)
        self.assertEqual("".join(textproc.sentences(text)), text)
        self.assertEqual("".join(textproc.pieces(text, 30)), text)

    def test_word_times(self):
        for text in ("今日はとても天気がいいですね。", "我给你讲一个故事。", "Bonjour ! Ça va ?", "Привет, как дела?"):
            w = subs.word_times([(0.0, 3.0, text)])
            self.assertEqual("".join(x[2] for x in w), text.replace(" ", ""))
            self.assertGreater(len(w), 1)
            self.assertAlmostEqual(w[-1][1], 3.0)
            self.assertFalse(any(x[2] in "!?" for x in w))

    def test_count(self):
        self.assertEqual(textproc.count_words("one two three"), 3)
        self.assertEqual(textproc.count_words("我给你讲一个故事。"), 5)

    def test_chinese_numbers(self):
        for n, s in ((7, "七"), (12, "十二"), (20, "二十"), (105, "一百零五"), (110, "一百一十"), (2024, "二千零二十四"),
                     (10250, "一万零二百五十")):
            self.assertEqual(chinese.number(n), s)
        self.assertEqual(chinese.spell_numbers("2024年有50%"), "二零二四年有百分之五十")
        self.assertEqual(chinese.phonemes("你好"), ["n", "i", "3", "h", "ao", "3"])

    def test_every_language_has_voice_and_package(self):
        for la in lang.LANGS:
            v = lang.resolve_voice({"voice": {"engine": "kokoro", "voice": "am_michael"}}, la)
            self.assertIn(la, lang.VOICES[v["voice"]]["langs"])
        for v in lang.VOICES.values():
            p = lang.PACKAGES[v["package"]]
            self.assertTrue(p["license"] and p["url"] and p["mb"])
            if "CC BY" in v["license"] and v["langs"] != ["de"]:
                self.assertIn("CC BY", v["credit"])          # Namensnennung landet in der Beschreibung

    def test_no_forbidden_voices(self):   # Lizenz erlaubt keine veröffentlichten Videos
        for bad in ("thorsten-high", "pavoque", "huayan", "xiao_ya", "tsync2", "saspeech", "marylux", "lessac"):
            self.assertFalse([p for p in lang.PACKAGES if bad in p])

    def test_loaded_voice_is_preferred(self):
        prof = {"voice": {"engine": "kokoro", "voice": "am_michael"}, "de": {"voice": {"voice": "st_M1", "speed": 1.2}}}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(lang.profile_voice(prof, "de", d)["voice"], "st_M1")      # nichts geladen: Einstellung gilt
            os.makedirs(os.path.join(d, "piper"))
            for f in lang.package_files("de_DE-thorsten-medium"):
                open(os.path.join(d, *f.split("/")), "w").close()
            self.assertEqual(lang.profile_voice(prof, "de", d)["voice"], "de_thorsten")
            self.assertEqual(lang.profile_voice(prof, "fr", d)["voice"], "st_M1")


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


class Speaking(unittest.TestCase):
    """Mehrere Sätze am Stück sprechen und an den Sprechpausen wieder trennen."""
    sents = ["Ein kurzer Satz.", "Hier kommt ein deutlich längerer zweiter Satz.", "Und Schluss."]

    def tone(self, secs):
        import numpy as np
        return 0.5 * np.sin(np.arange(int(secs * tts.SR)) * 0.05).astype("float32")

    def audio(self, *parts):      # Zahl > 0: Ton, Zahl < 0: Stille (Sekunden)
        import numpy as np
        return np.concatenate([self.tone(p) if p > 0 else np.zeros(int(-p * tts.SR), "float32") for p in parts])

    def test_respell(self):
        r = aussprache.respell
        self.assertEqual(r("Altes Heu, eine instabile Leiter und die Chefinnen am See.", "de"),
                         "Altes Hoi, eine instaabile Leiter und die Scheffinnen am Seh.")
        self.assertEqual(r("Heute scheute das Pferd die Seele der Museen.", "de"), "Heute scheute das Pferd die Seele der Museen.")
        self.assertEqual(r("I see the axt.", "en"), "I see the axt.")

    def test_groups(self):
        self.assertEqual(tts.groups(self.sents, 70), [[0, 1], [2]])
        self.assertEqual(tts.groups(self.sents, 0), [[0], [1], [2]])

    def test_split(self):
        # die kurze Pause nach dem Komma im zweiten Satz ist keine Satzgrenze
        clips = tts.split_at_pauses(self.audio(1, -0.4, 1.4, -0.15, 1.4, -0.5, 0.8), self.sents)
        self.assertEqual([round(len(a) / tts.SR, 1) for a, _ in clips], [1.0, 3.0, 0.8])
        self.assertAlmostEqual(clips[0][1], 0.34, delta=0.03)
        self.assertIsNone(clips[2][1])

    def test_punchline_gets_a_pause(self):
        s = ["Mein Nachbar hat gestern wirklich meinen kleinen Gartenzwerg verklagt.", "Nicht mich.", "Den Zwerg.",
             "Plötzlich klingelte es an der Tür.", "Er hatte einen Anwalt dabei."]
        tempo, pause = zip(*vortrag.score(s))
        self.assertEqual(pause[:4], (vortrag.POINT, vortrag.CALM, vortrag.TURNING, vortrag.LAST))
        # Absätze zählen, aber nicht, wenn jeder Satz einer ist
        self.assertEqual(vortrag.score(s, {0, 2})[1][1], vortrag.PARAGRAPH)
        self.assertEqual(vortrag.score(s, {0, 1, 2, 3, 4}), vortrag.score(s))
        self.assertEqual(textproc.paragraph_starts("Eins. Zwei.\n\nDrei. Vier.\nFünf."), {0, 2, 4})
        self.assertTrue(tempo[1] < 1 and tempo[4] < 1 and tempo[2] == 1)

    def test_unclear(self):
        self.assertIsNone(tts.split_at_pauses(self.audio(5), self.sents))

    def test_speak_falls_back(self):
        class Flat:      # macht nie Pausen: dann wird jeder Satz einzeln gesprochen
            calls = []

            def synth(_, text, voice):
                Flat.calls.append(text)
                return self.tone(1)
        old, tts.get_engine = tts.get_engine, lambda *a: Flat()
        try:
            out = tts.speak(self.sents, {"engine": "supertonic"}, "", 0.35)
        finally:
            tts.get_engine = old
        self.assertEqual([p for _, p in out], [max(0.35, p) for _, p in vortrag.score(self.sents)])
        self.assertEqual(Flat.calls, [" ".join(self.sents), *self.sents])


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
