"""python -m unittest tests.test_stadt   (Riesen über der Stadt, Stil „In dieser Stadt“)"""
import json
import os
import unittest

import factory
from rvf import cartoon_plan, stadt, storygen


def plan(settings):
    return {"scenes": [{"first_sentence": i, "last_sentence": i, "setting": s} for i, s in enumerate(settings)]}


class Giants(unittest.TestCase):
    def test_find(self):
        for text, kind in {"Hier schläft eine Riesenente.": "ente", "A giant duck sleeps here.": "ente", "Eine riesige, dicke Katze": "katze",
                           "ein haushohes Baby": "baby", "Ein Riesenhamster!": "hamster", "Meine Katze ist süß.": None,
                           "Ein Riesenproblem mit Enten im Park und einer Katze.": None, "a huge problem for the whole town, said the baby": None}.items():
            self.assertEqual(stadt.find(text), kind, text)

    def test_sleeps_until_it_wakes(self):
        texts = ["In dieser Stadt schläft eine Riesenente", "Niemand darf sie wecken, damit sie nicht aufwacht.", "Ich ging in die Küche.",
                 "Mir fiel ein Topf herunter.", "Dann wachte die Riesenente auf.", "Sie sah mich an.", "Nach dem Lied ist sie wieder eingeschlafen."]
        p = stadt.giants(plan(["outside", "none", "kitchen", "outside", "outside", "party", "outside"]), texts)
        self.assertEqual([s.get("giant") for s in p["scenes"]],
                         ["ente_schlaf", "ente_schlaf", None, "ente_schlaf", "ente_wach", "ente_wach", "ente_schlaf"])

    def test_appears_with_its_first_sentence(self):
        p = stadt.giants(plan(["none"] * 3), ["Mein erster Tag", "Alles war still.", "A giant cat looked over the roofs."])
        self.assertEqual([s.get("giant") for s in p["scenes"]], [None, None, "katze_wach"])

    def test_other_stories_stay_as_they_are(self):
        self.assertNotIn("giant", json.dumps(stadt.giants(plan(["outside"]), ["Meine Katze schläft."])))

    def test_plan_without_model(self):
        texts = ["A giant duck sleeps behind the bakery.", "Then it woke up."]
        p = cartoon_plan.stadt.giants(cartoon_plan.fallback("In this town", texts), ["In this town"] + texts)
        self.assertEqual(p["scenes"][-1]["giant"], "ente_wach")

    def test_images_exist(self):
        folder = os.path.join(factory.BASE, "cartoon", "public", "stadt")
        with open(os.path.join(folder, "kit.json"), encoding="utf-8") as f:
            kit = json.load(f)
        names = [f"riese/{k}_{z}" for k in stadt.KINDS for z in ("schlaf", "wach")] + ["riese/schild", "ort/strasse", "ort/platz", "ort/nacht"]
        for n in names:
            self.assertIn(n, kit)
        for n in kit:
            self.assertTrue(os.path.exists(os.path.join(folder, n + ".webp")), n)


class Kind(unittest.TestCase):
    def test_rules(self):
        self.assertIn("In dieser Stadt laufen alle", storygen.style_for("stadt", language="de"))
        self.assertIn("In this town, everybody walks", storygen.style_for("stadt", language="en"))


if __name__ == "__main__":
    unittest.main()
