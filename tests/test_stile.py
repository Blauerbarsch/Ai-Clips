"""python -m unittest tests.test_stile"""
import json
import os
import pathlib
import re
import shutil
import subprocess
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
                if not s.get("engine"):        # „engine“ = wird nicht von Remotion gezeichnet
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
        for w in cp.SPACE + ["robot"] + cp.ALIENS:
            self.assertIn(f'case "{w}"', space)
        with open(os.path.join(src, "sound.ts"), encoding="utf-8") as f:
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

    def test_places_of_the_past_are_drawn(self):
        with open(os.path.join(BASE, "cartoon", "src", "past.tsx"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(json.loads(re.search(r"PAST = (\[.*?\])", src)[1]), cp.PAST + cp.NATURE)
        for w in cp.PAST[1:] + cp.NATURE:
            self.assertIn(f'case "{w}"', src)

    def test_viking_story(self):
        texts = ["Du musst bei den Wikingern einen Kompass bauen", "Björn der Wikinger lacht dich aus.", "Du gehst in den Steinbruch.", "Dort suchst du lange.",
                 "Dann segelt ihr los.", "Zurück im Dorf jubeln alle."]
        def line(place):
            return cp._scene_from_line(1, [place, "me Smile + bjorn Calm"], cast, True)
        cast = {"me": {"hair": "Short", "color": "#ffd54f", "species": "human", "outfit": "plain"},
                "bjorn": {"hair": "Beanie", "color": "#f48fb1", "species": "human", "outfit": "suit"},
                "ulf": {"hair": "Short", "color": "#90caf9"}}
        plan = {"cast": cast, "scenes": [{**line("village"), "first_sentence": i, "last_sentence": i} for i in range(6)]}
        cp._long_ago(plan, texts)
        self.assertEqual([s["setting"] for s in plan["scenes"]], ["fjord", "fjord", "quarry", "quarry", "sea", "fjord"])
        self.assertEqual((cast["me"]["species"], cast["bjorn"]["species"], cast["ulf"]["facialHair"]), ("human", "viking", "Full"))
        self.assertNotIn("outfit", cast["bjorn"])
        self.assertNotEqual(cast["bjorn"]["hair"], "Beanie")
        modern = {"cast": {"me": {"outfit": "suit"}}, "scenes": [{**line("office"), "first_sentence": 0, "last_sentence": 0}]}
        cp._long_ago(modern, ["Mein Chef stand im Büro"])
        self.assertEqual((modern["cast"]["me"]["outfit"], modern["scenes"][0]["setting"]), ("suit", "office"))
        p = cp.fallback(texts[0], texts[1:])
        self.assertEqual(p["cast"]["them"]["species"], "viking")
        self.assertIn("quarry", [s["setting"] for s in p["scenes"]])

    def test_sounds_are_rare_and_cuts_are_silent(self):
        node = shutil.which("node")
        if not node or subprocess.run([node, "--experimental-strip-types", "-e", ""], capture_output=True).returncode:
            self.skipTest("Node.js ab 22.6 fehlt")
        with open(os.path.join(BASE, "library", "stories.json"), encoding="utf-8") as f:
            plans = [s["plan"]["scenes"] for s in json.load(f)]
        jobs = [[{**sc, "start": i * 2.5, "end": i * 2.5 + 2.5} for i, sc in enumerate(p)] for p in plans]
        quiet = [{"start": i, "end": i + 1, "actors": [], "item": "none", "beat_sfx": "none"} for i in range(9)]
        code = ("const {soundtrack}=await import(process.argv[1]);let s='';for await(const c of process.stdin)s+=c;"
                "console.log(JSON.stringify(JSON.parse(s).map((scenes)=>soundtrack({scenes}))))")
        url = pathlib.Path(BASE, "cartoon", "src", "sound.ts").as_uri()
        r = subprocess.run([node, "--experimental-strip-types", "--input-type=module", "-e", code, url],
                           input=json.dumps(jobs + [quiet]), capture_output=True, text=True, encoding="utf-8", check=True)
        *tracks, none = json.loads(r.stdout)
        self.assertEqual(none, [])
        for hits in tracks:
            self.assertTrue(hits)
            for a, b in zip(hits, hits[1:]):
                self.assertGreaterEqual(b["at"] - a["at"], 1.6 - 1e-6)
            for k, a in enumerate(hits):
                self.assertFalse([b for b in hits[k + 1:] if b["name"] == a["name"] and b["at"] - a["at"] < 7 - 1e-6])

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
