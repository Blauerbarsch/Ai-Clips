"""python -m unittest tests.test_film"""
import os
import re
import tempfile
import unittest
from unittest import mock

import numpy as np

from rvf import clips, film, film_plan as fp, film_ton, lang, llm, setup, styles

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAST = {"me": {"kind": "boy"}, "mom": {"kind": "woman"}}


def source(name):
    with open(os.path.join(BASE, "blender", "film", name), encoding="utf-8") as f:
        return f.read()


class Film(unittest.TestCase):
    def test_planner_and_blender_know_the_same_words(self):
        spiel, orte, drehen, figur = map(source, ("spiel.py", "orte.py", "drehen.py", "figur.py"))
        self.assertEqual(set(re.findall(r"\w+", re.search(r"f in \(hallway.*?\)", orte)[0])) - {"f", "in"}, set(fp.PLACES))
        acts = re.search(r"HANDLUNGEN = \{f.__name__: f for f in \((.*?)\)\}", spiel, re.S)[1]
        self.assertEqual(set(re.findall(r"\w+", acts)), set(fp.ACTS))
        self.assertEqual(set(re.findall(r'^    "(\w+)": \(dict', spiel, re.M)), set(fp.FEELS))
        self.assertEqual(set(re.findall(r'"(\w+)": \(', re.search(r"KAMERA = \{.*?\n\n", drehen, re.S)[0])), set(fp.CAMERAS))
        things = re.search(r"EIGENE = \{.*?\}", spiel)[0] + re.search(r"AUS_DINGE = .*", spiel)[0]
        self.assertEqual(set(re.findall(r'"(\w+)"', things)), set(fp.THINGS))
        self.assertEqual(set(re.findall(r'"(\w+)"', re.search(r"EREIGNISSE = .*", spiel)[0])), set(fp.EVENTS))
        for words, table in ((fp.HAIR_COLORS, "HAAR"), (fp.SKIN, "HAUT"), (fp.COLORS, "FARBE"), (fp.KINDS, "GROESSE")):
            self.assertEqual(set(re.findall(r'"(\w+)":', re.search(rf"^{table} = \{{.*?\}}", figur, re.S | re.M)[0])), set(words))

    def test_groups_exist_in_blender(self):
        table = re.search(r"GRUPPEN = \{.*?\}", source("gruppen.py"), re.S)[0]
        self.assertEqual(set(re.findall(r'"(\w+)": ', table)), set(fp.GROUPS))
        self.assertLessEqual(set(fp.NOUNS), set(fp.GROUPS))

    def test_numbers_in_the_text(self):
        for text, want in {"Es waren genau zwölf.": (12, True), "Um zwei Uhr waren es immer noch zwölf.": (12, True), "Vor der Tür standen drei Hunde.": (3, False),
                           "Nach zwei Jahren kam er.": (0, False), "Es kostete 20 Euro.": (0, False), "Zimmer 12 war leer.": (0, False), "I had 3 cars at 5 am": (3, False)}.items():
            self.assertEqual(fp.number(text), want, text)
        self.assertEqual(fp.named("Zähl jede Stunde die Puppen."), ("doll", 0))
        self.assertEqual(fp.named("Vor der Tür standen drei Hunde."), ("dog", 3))
        self.assertIsNone(fp.named("Ich habe keine Katze."))
        self.assertIsNone(fp.named("Sie scattered das Automatengeräusch."))

    def test_twelve_dolls_are_twelve_dolls(self):
        texts = ["Nachtjob", "Zähl jede Stunde die Puppen.", "Es waren genau zwölf.", "Dann rief der Chef an.", "Ich zählte noch einmal.", "Dreizehn.", "Hinter mir stand eine Puppe."]
        cast = {**CAST, "thing": {"kind": "mannequin"}}
        lines = ("mall night | wide: me stand", "mall night; many mannequin | medium: me point", "- | face: me count | medium: me stand", "office night | face: me phone", "mall night | medium: me count",
                 "- | face: me freeze shocked", "- | low: thing hold creepy + me freeze; sign \"X\"")
        p = {"mood": "eerie", "cast": cast, "scenes": [fp._fix_scene(fp._scene(i, t.split("|"), cast), cast) for i, t in enumerate(lines)]}
        fp._connect(p, texts)
        g = [s["shots"][0]["group"] for s in p["scenes"]]
        self.assertEqual([x and (x["what"], x["n"], x["extra"]) for x in g],
                         [("mannequin", 12, False), ("mannequin", 12, False), ("mannequin", 12, False), None, ("mannequin", 12, False), ("mannequin", 13, True), ("mannequin", 12, False)])
        self.assertEqual([s["shots"][0]["camera"] for s in p["scenes"]][1:3], ["group", "group"])
        self.assertTrue(g[2]["tags"] and g[5]["tags"])
        self.assertEqual(p["scenes"][2]["shots"][0]["actors"][0]["act"], "count")

    def test_phone_calls_show_both_sides(self):
        cast = {**CAST, "boss": {"kind": "man"}}
        lines = ("mall night | side: boss give + me grab; note \"A\" | face: me read", "mall night | side: me phone", "mall night | face: boss listen", "mall night | face: boss whisper | face: me shiver", "mall night | wide: me turn")
        p = {"mood": "eerie", "cast": cast, "scenes": [fp._fix_scene(fp._scene(i, t.split("|"), cast), cast) for i, t in enumerate(lines)]}
        fp._connect(p)
        self.assertEqual([[x["place"] for x in s["shots"]] for s in p["scenes"]], [["office"] * 2, ["mall"], ["office"], ["office", "mall"], ["mall"]])
        self.assertEqual(p["scenes"][3]["shots"][0]["actors"][0]["act"], "phone")
        self.assertEqual(fp.speakers(p, ["Ich rief an.", "Er war still.", "„Lauf weg!“"]), {3: "boss"})

    def test_doll_in_a_shot_becomes_a_character(self):
        cast = {k: dict(v) for k, v in CAST.items()}
        s = fp._scene(0, ["mall night", "wide: me count scared + 12 doll", "face: 1 doll stare creepy; sign \"X\""], cast)
        self.assertEqual(s["group"], {"what": "doll", "n": 12})
        self.assertEqual((cast["doll"]["kind"], s["shots"][1]["actors"][0]["id"]), ("doll", "doll"))

    def test_forgotten_things_are_added(self):
        p = {"mood": "eerie", "cast": CAST, "scenes": [fp._fix_scene(fp._scene(i, ["park night", "medium: me stand"], CAST), CAST) for i in range(3)]}
        fp._connect(p, ["Titel", "Dort standen fünf Kerzen im Gras.", "Ich lief weg."])
        self.assertEqual([s["group"] and (s["group"]["what"], s["group"]["n"]) for s in p["scenes"]], [("candle", 5)] * 3)
        self.assertEqual(p["scenes"][1]["shots"][0]["camera"], "group")

    def test_line_becomes_scene(self):
        s = fp._fix_scene(fp._scene(3, 'hallway night | wide: me sneak scared + mom stare creepy; note "NICHT ÖFFNEN"; flicker | peephole: mom cry sad'.split("|"), CAST), CAST)
        self.assertEqual((s["place"], s["time"], len(s["shots"])), ("hallway", "night", 2))
        a, b = s["shots"]
        self.assertEqual((a["camera"], a["thing"], a["text"], a["event"]), ("wide", "note", "NICHT ÖFFNEN", "flicker"))
        self.assertEqual([(x["id"], x["act"], x["feel"]) for x in a["actors"]], [("me", "sneak", "scared"), ("mom", "stare", "creepy")])
        self.assertEqual((b["camera"], b["actors"][0]["id"]), ("peephole", "mom"))

    def test_nonsense_stays_drawable(self):
        for text in ("", "- | -", "moon now | banana: ghost explode | x", "kitchen | thing: me hold", "store | peephole: me knock"):
            s = fp._fix_scene(fp._scene(0, (text + "|").split("|"), CAST), CAST)
            self.assertTrue(s["shots"])
            for shot in s["shots"]:
                self.assertIn(shot["camera"], fp.CAMERAS)
                self.assertTrue(shot["actors"] or shot["thing"] or shot["event"])
                self.assertFalse(shot["camera"] == "thing" and not shot["thing"])
                self.assertFalse(shot["camera"] == "peephole" and shot["actors"][0]["id"] == "me")

    def test_door_scenes_happen_at_the_door(self):
        p = {"mood": "eerie", "cast": CAST, "scenes": [fp._fix_scene(fp._scene(i, t.split("|"), CAST), CAST) for i, t in enumerate(
            ("bedroom night | face: me wake scared", "- | medium: -; ; knock | medium: me peek scared", "street | wide: mom knock sad"))]}
        fp._connect(p)
        self.assertEqual([[x["place"] for x in s["shots"]] for s in p["scenes"]], [["bedroom"], ["hallway", "hallway"], ["porch"]])
        cams = [x["camera"] for s in p["scenes"] for x in s["shots"]]
        self.assertFalse(any(a == b for a, b in zip(cams, cams[1:])))

    def test_shots_have_no_gaps_and_no_long_takes(self):
        with mock.patch.object(llm, "chat", side_effect=llm.LLMError("aus")):
            p = fp.plan("Es klopft jede Nacht", ["Ich ging zur Tür.", "Mein Chef schrie mich an, obwohl ich nichts getan hatte.", "Dann lachte er."], {}, lambda m: None)
        self.assertTrue(p["fallback"])
        shots = film.frames(fp.shots(p, {0: 0, 1: 2.0, 2: 3.1, 3: 12.4}, 14.03), 14.03)
        self.assertEqual(shots[0]["t0"], 0)
        for a, b in zip(shots, shots[1:]):
            self.assertAlmostEqual(a["t0"] + a["dur"], b["t0"])
        self.assertAlmostEqual(sum(s["dur"] for s in shots), round(14.03 * film.FPS) / film.FPS)
        self.assertLess(max(s["dur"] for s in shots), 4.8)

    def test_speakers(self):
        p = {"cast": CAST, "scenes": [fp._fix_scene(fp._scene(i, t.split("|"), CAST), CAST) for i, t in enumerate(
            ("street | wide: me stand", "porch | face: mom talk sad", "porch | face: mom talk", "porch | face: me talk + mom stand", "porch | face: mom talk"))]}
        said = ["„Mach auf, Schatz.", "Mir ist so kalt.“", "„Nein“, sagte ich.", "Sie weinte."]
        self.assertEqual(fp.speakers(p, said), {1: "mom", 2: "mom"})
        self.assertEqual(fp.speakers(p, ['"Open the door."', "She cried.", '"No."', '"Please," she said.']), {1: "mom"})

    def test_second_voice(self):
        with mock.patch.object(lang, "installed", return_value=True):
            v = lang.partner({"engine": "supertonic", "voice": "st_M5"}, "de", True, "x")
            self.assertEqual((v["engine"], v["lang"], lang.VOICES[v["voice"]]["gender"]), ("supertonic", "de", "f"))
            self.assertNotEqual(lang.partner({"engine": "qwen", "voice": "qw_mann"}, "de", False, "x")["voice"], "qw_mann")
        with mock.patch.object(lang, "installed", return_value=False):
            self.assertIsNone(lang.partner({"engine": "qwen", "voice": "qw_mann"}, "de", True, "x"))

    def test_captions(self):
        words = [(0, .3, "Und", 0), (.3, .6, "es", 0), (.6, .9, "gibt", 0), (.9, 1.5, "Regeln:", 0), (1.8, 2.4, "{Niemals}", 0)]
        lines = [x for x in film.captions(words, 1080, 1920).splitlines() if x.startswith("Dialogue")]
        self.assertEqual([x.rsplit("}", 1)[1] for x in lines], ["und es gibt", "regeln", "(niemals)"])
        self.assertIn("Style: Film,", film.captions([], 1080, 1920))

    def test_size(self):
        for w, h in ((1080, 1920), (1920, 1080), (1080, 1080), (720, 1280)):
            a, b = film.size(w, h)
            self.assertTrue(a % 2 == b % 2 == 0)
            self.assertAlmostEqual(a / b, w / h, delta=.01)
            self.assertLess(a * b, film.AREA * 1.02)

    def test_sound_for_every_action_and_mood(self):
        import soundfile as sf
        shot = {"t0": 0, "dur": .5, "place": "hallway", "time": "night", "camera": "face", "thing": "note"}
        with tempfile.TemporaryDirectory() as d:
            for k, mood in enumerate(fp.MOODS):
                shots = [{**shot, "t0": i * .5, "event": (fp.EVENTS + [""])[i % 7], "actors": [{"act": a, "feel": "scared"}]} for i, a in enumerate(fp.ACTS[k::5])]
                p = os.path.join(d, mood + ".wav")
                film_ton.mischen(p, np.sin(np.arange(24000 * 5) * .05) * .3, 24000, shots, mood, 5.0, os.path.join(BASE, "cartoon", "public", "music.wav"))
                a, sr = sf.read(p)
                self.assertEqual((sr, a.shape), (48000, (240000, 2)))
                self.assertTrue(np.isfinite(a).all() and .05 < np.abs(a).max() < 1)

    def test_first_picture_is_not_dark(self):
        p = fp.fallback("Titel", ["Es wurde dunkel."])
        for sc in p["scenes"]:
            sc["shots"][0]["event"] = "lights_out"
        out = fp.shots(p, {0: 0.0, 1: 1.5}, 3.0)
        self.assertEqual(out[0]["event"], "flicker")
        self.assertIn("lights_out", [s["event"] for s in out[1:]])

    def test_narrators_and_default_voice(self):
        import json
        with open(os.path.join(BASE, "rvf", "stimmen", "vorlagen.json"), encoding="utf-8") as f:
            texts = json.load(f)
        for vid in ("qw_tief", "qw_jung", "qw_hell", "qw_mia"):
            ref = lang.VOICES[vid]["spec"]["ref"]
            self.assertTrue(texts[ref])
            self.assertTrue(os.path.exists(os.path.join(BASE, "rvf", "stimmen", ref + ".flac")))
        prof = {"voice": {"engine": "kokoro", "voice": "am_michael"}}
        with mock.patch.object(lang, "installed", return_value=True):
            self.assertEqual(lang.default_voice(prof, "de", "x", "film")["voice"], "qw_tief")
            self.assertEqual(lang.default_voice(prof, "de", "x", "clay"), lang.profile_voice(prof, "de", "x"))
        with mock.patch.object(lang, "installed", return_value=False):
            self.assertEqual(lang.default_voice(prof, "de", "x", "film"), lang.profile_voice(prof, "de", "x"))

    def test_setup_and_missing_blender(self):
        cfg = {"global": {"models_dir": "/gibt/es/nicht"}}
        with mock.patch.object(film, "python", return_value=""):
            item = film.check(BASE, cfg)
            self.assertEqual((item["state"], item["need"], item["actions"][0]["id"]), ("warn", False, "film"))
            with self.assertRaisesRegex(RuntimeError, "Einrichtung"):
                film.need("/gibt/es/nicht")
        self.assertIn("film", setup.steps())
        self.assertEqual(styles.STYLES["film"]["engine"], "film")
        self.assertEqual(clips.choice({"visual": "film", "motion": "clips"})[0], "figures")
