"""python -m unittest tests.test_things"""
import http.client
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from PIL import Image, ImageDraw

from rvf import cartoon_plan as cp, comfy, styles, things, visuals

CAST = {"ich": {"hair": "Long", "color": "#fff"}, "anna": {"hair": "Bun", "color": "#69f0ae"}}


def scene(line, i=0):
    return cp._fix_scene(cp._scene_from_line(i, line.split("|"), CAST, False), CAST)


def ring(back):
    """Rotes Ding mit Loch auf einfarbigem Grund."""
    img = Image.new("RGB", (200, 200), back)
    ImageDraw.Draw(img).ellipse((40, 40, 160, 160), outline="#c02020", width=20)
    return img


class Things(unittest.TestCase):
    def test_unknown_thing_is_drawn_and_known_one_is_not(self):
        s = scene('market | - | a bicycle made of mud "MEIN RAD" | PLATSCH! | - | break')
        self.assertEqual((s["show"], s["show_move"], s["item"], s["item_label"], s["actors"]), ("bicycle made of mud", "break", "none", "MEIN RAD", []))
        s = scene("kitchen | ich Smile | cake | - | - | -")
        self.assertEqual((s["show"], s["item"], len(s["actors"])), ("", "cake", 1))
        self.assertEqual(scene("outside | ich Smile | car made of cheese | - | - | -")["show"], "car made of cheese")
        s = scene("outside | ich Smile | mud bicycle | - | - | -")
        self.assertEqual((s["actors"][0]["size"], s["actors"][0]["x"]), ("full", -0.8))     # macht Platz für das Ding
        self.assertEqual(len(scene("outside | - | - | - | - | -")["actors"]), 1)            # nie ein leeres Bild

    def test_sentence_gives_the_move(self):
        def move(show, text, given="none"):
            return cp._moving({"show": show, "show_move": given}, text)["show_move"]
        self.assertEqual(move("space rocket", "Das Gas drückt die Rakete nach oben."), "launch")
        self.assertEqual(move("mud bicycle", "Es geht nach oben."), "none")          # nur Raketen heben mit Feuer ab
        self.assertEqual(move("mud bicycle", "Das Fahrrad zerbricht unter dir."), "break")
        self.assertEqual(move("mud bicycle", "Es zerbricht.", "spin"), "spin")

    def test_forgotten_main_character_is_added(self):
        cast = {"schmied": {"hair": "Bald", "color": "#ffd54f"}}
        s = cp._fix_scene(cp._scene_from_line(0, "village | me Fear | mud bicycle | - | - | -".split("|"), cast, True), cast)
        self.assertEqual(([a["id"] for a in s["actors"]], cast["me"]["color"]), (["me"], "#69f0ae"))

    def test_explainer_has_no_people(self):
        lines = ["space | ich Smile | - | - | ich: Hallo | -", "space | ich Awe | rocket engine cut open | WUSCH! | - | launch",
                 "space | anna Smile | - | - | - | -", "space | - | planet | - | - | -"]
        plan = cp.only_things({"topic": "space rocket", "scenes": [scene(x, i) for i, x in enumerate(lines)]})
        self.assertTrue(all(not s["actors"] and not s["bubble"] for s in plan["scenes"]))
        self.assertEqual([s["show"] or s["item"] for s in plan["scenes"]], ["space rocket", "rocket engine cut open", "rocket engine cut open", "planet"])

    def test_cutout(self):
        img = things.cutout(ring("white"), border=True)
        self.assertEqual((img.getpixel((0, 0))[3], img.getpixel((img.width // 2, img.height // 2))[:3]), (0, (255, 255, 255)))
        img = things.cutout(ring((30, 220, 40)), border=False)
        self.assertEqual(img.getpixel((img.width // 2, img.height // 2))[3], 0)               # durch das Loch sieht man hindurch
        self.assertEqual(img.getpixel((img.width // 2, 8))[3], 255)
        self.assertEqual(things.cutout(Image.new("RGB", (200, 200), "white")).getpixel((0, 0))[3], 255)   # nichts da: Bildkarte

    def test_every_style_has_its_own_look(self):
        looks = {k: things.prompt("rocket", k) for k in styles.STYLES}
        self.assertIn("comic sticker", looks["cartoon"])
        self.assertIn("claymation", looks["knete"])
        self.assertIn("green background", looks["knete"])
        self.assertIn("blue background", things.prompt("green frog", "knete"))

    def test_draw_attach_and_failure(self):
        plan = {"scenes": [scene("outside | - | mud bicycle | - | - | -"), scene("outside | ich Smile | mud bicycle | - | - | -", 1),
                           scene("outside | - | cheese car | - | - | -", 2)]}
        cfg = {"global": {"draw_things": True, "comfy": {"url": "http://127.0.0.1:9", "dir": "/gibt/es/nicht"}}}

        def fake(flow, values, out, timeout):
            ring("white").save(out, "PNG")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need", mock.MagicMock()), \
                mock.patch.object(things, "_has_model", return_value=True), mock.patch.object(visuals, "comfy_run", side_effect=fake) as run:
            images = things.draw(plan, "cartoon", cfg, tmp, lambda m: None)
            self.assertEqual((sorted(images), run.call_count), (["cheese car", "mud bicycle"], 2))
            things.draw(plan, "cartoon", cfg, tmp, lambda m: None)
            self.assertEqual(run.call_count, 2)                                              # zweites Mal aus dem Zwischenspeicher
            self.assertEqual(things.draw(plan, "cartoon", {"global": {**cfg["global"], "draw_things": False}}, tmp, lambda m: None), {})  # aus: auch keine alten Bilder
            scs = [dict(s) for s in plan["scenes"]]
            things.attach(scs, images, CAST, tmp, "jobs/x")
            self.assertEqual([s["shown"]["src"] for s in scs], ["jobs/x/thing_0.png", "jobs/x/thing_0.png", "jobs/x/thing_1.png"])
            self.assertTrue(os.path.exists(os.path.join(tmp, "thing_1.png")))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need", side_effect=RuntimeError("ComfyUI nicht gefunden")):
            log = []
            self.assertEqual(things.draw(plan, "cartoon", cfg, tmp, log.append), {})
            self.assertIn("ComfyUI nicht gefunden", " ".join(log))
            scs = [dict(s) for s in plan["scenes"]]
            things.attach(scs, {}, CAST, tmp, "jobs/x")
            self.assertTrue(all(s["actors"] and "shown" not in s for s in scs))

    def test_no_start_without_switch_or_model(self):
        plan = {"scenes": [scene("outside | - | mud bicycle | - | - | -")]}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need", mock.MagicMock()) as need, \
                mock.patch.object(things, "_has_model", return_value=True):
            os.makedirs(os.path.join(tmp, "models", "checkpoints"))
            os.makedirs(os.path.join(tmp, "custom_nodes"))
            open(os.path.join(tmp, "main.py"), "w").close()
            cfg = {"global": {"draw_things": False, "comfy": {"dir": tmp}}}
            self.assertEqual(things.draw(plan, "cartoon", cfg, tmp, lambda m: None), {})      # Schalter aus
            cfg["global"]["draw_things"] = True
            self.assertIs(things.model_on_disk(cfg), False)
            log = []
            self.assertEqual(things.draw(plan, "cartoon", cfg, tmp, log.append), {})
            self.assertIn("Bild-Modell fehlt", " ".join(log))
            need.assert_not_called()
            open(os.path.join(tmp, "models", "checkpoints", things.MODEL), "w").close()
            need.side_effect = RuntimeError("Zu wenig freier Grafikspeicher")
            self.assertEqual(things.draw(plan, "cartoon", cfg, tmp, lambda m: None), {})
            need.reset_mock(side_effect=True)
            for e in (TimeoutError("zu langsam"), urllib.error.URLError("weg"), http.client.IncompleteRead(b""), TypeError("?")):
                with mock.patch.object(visuals, "comfy_run", side_effect=e):
                    self.assertEqual(things.draw(plan, "cartoon", cfg, tmp, lambda m: None), {})
            self.assertEqual(need.call_count, 4)


if __name__ == "__main__":
    unittest.main()
