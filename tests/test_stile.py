"""python -m unittest tests.test_stile"""
import json
import os
import re
import unittest

from rvf import cartoon_plan as cp, lang as langs, jobs, styles

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Stile(unittest.TestCase):
    def test_every_style_is_complete(self):
        self.assertEqual(next(iter(styles.STYLES)), "cartoon")
        for k, s in styles.STYLES.items():
            with self.subTest(k):
                self.assertRegex(k, r"^[a-z0-9_]+$")
                self.assertTrue(s["name"] and s["text"])
                self.assertTrue(os.path.exists(os.path.join(styles.DIR, k, "index.tsx")))
                self.assertTrue(os.path.exists(os.path.join(BASE, "assets", "previews", k + ".jpg")))

    def test_unknown_falls_back(self):
        self.assertEqual(jobs.visual_or_default("lowpoly"), "cartoon")
        self.assertEqual(jobs.visual_or_default(None), "cartoon")

    def test_comfy_names(self):
        with open(os.path.join(BASE, "workflows", "comfyui_story_workflow.json"), encoding="utf-8") as f:
            self.assertIn("2D-Comic (Sticker-Cartoon)", json.dumps(json.load(f), ensure_ascii=False))
        self.assertEqual(jobs.LOOKS["2D-Comic (Sticker-Cartoon)"], "cartoon")
        self.assertEqual(len(jobs.LOOKS), len(styles.STYLES))   # keine doppelten Namen

    def test_rig_knows_the_whole_plan(self):
        with open(os.path.join(BASE, "cartoon", "src", "rig.tsx"), encoding="utf-8") as f:
            names = set(re.findall(r"\b([A-Z]\w+): (?:e\(|\{)", f.read()))
        self.assertEqual(set(cp.FACES + cp.BODY_FULL + cp.BODY_CLOSE) - names, set())

    def test_puppet_knows_all_faces_and_things(self):
        for name, want in (("puppet.ts", cp.FACES), ("furniture.tsx", cp.ITEMS[1:])):
            with open(os.path.join(BASE, "cartoon", "src", name), encoding="utf-8") as f:
                src = f.read()
            for w in want:
                self.assertRegex(src, rf'(\b{w}: \{{|case "{w}")')

    def test_space(self):
        src = os.path.join(BASE, "cartoon", "src")
        with open(os.path.join(src, "space.tsx"), encoding="utf-8") as f:
            space = f.read()
        for w in cp.SPACE + cp.SPECIES[2:]:
            self.assertIn(f'case "{w}"', space)
        with open(os.path.join(src, "Auto.tsx"), encoding="utf-8") as f:
            known = re.search(r"SFX_OK = new Set\(\[(.*?)\]", f.read())[1]
        for w in cp.SFX[1:]:
            self.assertIn(f'"{w}"', known)
            self.assertTrue(os.path.exists(os.path.join(BASE, "cartoon", "public", f"sfx_{w}.wav")), w)

    def test_fallback_only_goes_to_space_in_space_stories(self):
        p = cp.fallback("Der Alien-Kapitän mag unser Raumschiff nicht", ["Wir landeten auf einem fremden Planeten.", "Ich hatte Angst."])
        self.assertTrue(all(s["setting"] in cp.SPACE for s in p["scenes"]))
        self.assertTrue(p["cast"]["them"]["species"].startswith("alien_"))
        p = cp.fallback("My boss kept stealing my lunch", ["The shipping company called.", "He laughed at my new laptop."])
        self.assertFalse(any(s["setting"] in cp.SPACE for s in p["scenes"]))
        self.assertNotIn("species", p["cast"]["them"])

    def test_choice_only_on_last_part(self):
        def props(style):
            sc = {"start": 0, "end": 3, "setting": "home", "actors": [{"id": "a"}]}
            return {"style": style, "cast": {"a": {}}, "duration": 3, "scenes": [sc]}
        p = props("stick")
        styles.add_choice(p, langs.choice("de"), last_part=False)
        self.assertEqual(len(p["scenes"]), 1)
        styles.add_choice(p, langs.choice("de"))
        self.assertEqual((len(p["scenes"]), p["choiceStart"], p["scenes"][-1]["end"]), (2, 3, p["duration"]))
        p = props("cartoon")
        styles.add_choice(p, langs.choice("de"))
        self.assertNotIn("choice", p)
        self.assertEqual({k for k in langs.LANGS if len(set(langs.choice(k).values())) != 3}, set())
        self.assertEqual(set(langs.LANGS) - set(langs.CHOICE), set())


if __name__ == "__main__":
    unittest.main()


class TestNeuSchild(unittest.TestCase):
    def test_nur_getestete_ohne_schild(self):
        from rvf import styles
        l = {x["id"]: x for x in styles.looks("/nirgends")}
        self.assertFalse(l["cartoon"]["new"])
        for k, st in styles.STYLES.items():     # Schild genau dann, wenn "tested" fehlt
            self.assertEqual(l[k]["new"], not st.get("tested", False))
