"""python -m unittest tests.test_stile"""
import json
import os
import re
import unittest

from rvf import cartoon_plan as cp, jobs, styles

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


if __name__ == "__main__":
    unittest.main()
