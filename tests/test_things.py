"""python -m unittest tests.test_things"""
import http.client
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from PIL import Image, ImageDraw

from rvf import cartoon_plan as cp, comfy, llm, stock, styles, things, visuals

CAST = {"ich": {"hair": "Long", "color": "#fff"}, "anna": {"hair": "Bun", "color": "#69f0ae"}}


def scene(line, i=0):
    return cp._fix_scene(cp._scene_from_line(i, line.split("|"), CAST, False), CAST)


def ring(back):
    """Rotes Ding mit Loch auf einfarbigem Grund."""
    img = Image.new("RGB", (200, 200), back)
    ImageDraw.Draw(img).ellipse((40, 40, 160, 160), outline="#c02020", width=20)
    return img


class Things(unittest.TestCase):
    def setUp(self):         # ohne Sprachmodell: Bilder bleiben ungeprüft
        for name, value in (("require", {}), ("can_see", False), ("unload", None)):
            p = mock.patch.object(llm, name, return_value=value)
            p.start()
            self.addCleanup(p.stop)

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
        self.assertIsNone(things.cutout(Image.new("RGB", (200, 200), "white")))                # nichts da

    def test_small_things_are_kept(self):
        img = Image.new("RGB", (400, 400), "white")
        ImageDraw.Draw(img).rectangle((180, 190, 240, 196), fill="#555")
        self.assertIsNotNone(things.cutout(img))

    def test_stock(self):
        with open(os.path.join(os.path.dirname(things.__file__), "..", "cartoon", "src", "stock.tsx"), encoding="utf-8") as f:
            src = f.read()
        for name in set(stock.WORDS) - set(cp.ITEMS):
            self.assertRegex(src, rf"\b{name}: \(b")
        def name(what):
            return (stock.find(what) or {}).get("stock")
        for what, want in {"small iron needle": "needle", "Eisennadel": "needle", "bowl of water": "bowl", "grey seal": "seal", "wax seal": None, "Viking longship": "boat",
                           "Raumschiff": "ship", "stone quarry": None, "block of stone": "stone", "pair of glasses": "glasses", "Hering": "fish", "Eintrittskarte": None, "Schornstein": None,
                           "rocket engine cut open": None, "burning toaster": None, "": None}.items():
            self.assertEqual(name(what), want, what)
        self.assertTrue(stock.plain("wooden bowl") and not stock.plain("mud bicycle") and not stock.plain("toaster"))
        plan = {"scenes": [{"show": "iron needle", "actors": []}]}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need") as need:      # genau im Vorrat: ComfyUI bleibt aus
            things.draw(plan, "stick", {"global": {"draw_things": True}}, tmp, lambda m: None)
            need.assert_not_called()

    def test_blood_scares(self):
        s = {"first_sentence": 0, "show": "blood", "show_move": "none", "item": "none", "actors": [{"x": 1, "face": "SmileBig"}]}
        with mock.patch.object(llm, "chat", return_value="1 | - | - | SmileBig"):
            cp.drawable({"scenes": [s]}, ["Blut tropft auf den Boden."], lambda m: None)
        self.assertEqual(s["actors"][0]["face"], "Fear")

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

        def fake(flow, values, out, timeout, tick):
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
            self.assertEqual([s["shown"]["stock"] for s in scs], ["bicycle", "bicycle", "car"])      # dann hilft der feste Vorrat
            self.assertEqual(scs[0]["shown"]["tint"], stock.find("mud bicycle")["tint"])
            scs = [{**s, "show": "burning toaster"} if i else dict(s) for i, s in enumerate(plan["scenes"])]
            things.attach(scs, {}, CAST, tmp, "jobs/x")
            self.assertTrue(all(s["actors"] and "shown" not in s for s in scs[1:]))      # nie das vorige oder ein ähnliches Ding
            scs = [{**scs[1], "actors": [], "show": w} for w in ("rocket", "hot gas")]
            things.attach(scs, {}, CAST, tmp, "jobs/x")
            self.assertEqual([s["shown"]["stock"] for s in scs], ["rocket", "rocket"])      # Erklärvideo: das vorige Ding bleibt

    def test_same_things_share_a_picture(self):
        same = lambda a, b: things._words(a)[1] == things._words(b)[1]
        self.assertTrue(same("pair of glasses", "glasses") and same("bicycle made of mud", "mud bicycle"))
        self.assertFalse(same("wooden glasses", "glasses") or same("broken glasses", "glasses"))
        self.assertFalse(things.similar("iron pipe, broken in two", "iron pipe"))
        self.assertEqual(things._words("thin iron pipe, broken in two")[0], "pipe")
        self.assertTrue(things.similar("glasses", "wooden glasses made of oak"))
        self.assertFalse(things.similar("broken glasses", "glasses") or things.similar("rocket", "rocket engine")
                         or things.similar("mud bicycle", "wooden bicycle"))

    def test_orders_are_english_and_drawable(self):
        texts = ["Was wäre, wenn du eine Brille bauen müsstest?", "Du nimmst die Zange.", "Die Farben werden grell.", "Du hältst das Ding fest."]
        rows = [("Brille", []), ("Zange", [0]), ("grelle Farben", [0]), ("Dingsbums", [0])]

        def plan(actors=True):
            return {"scenes": [{"show": w, "show_move": "spin", "first_sentence": i, "item": "none",
                                "actors": [{"x": -0.8} for _ in a] if actors else []} for i, (w, a) in enumerate(rows)]}
        answer = "1 | round glasses with wooden frame | glasses | deep scratches\n2 | iron pliers, black | pliers | broken in two\n3 | - | - | Fear\n4 | hölzernes Ding | - | -"
        with mock.patch.object(llm, "chat", return_value=answer) as chat:
            p = cp.drawable(plan(), texts, lambda m: None)
            self.assertEqual([s["show"] for s in p["scenes"]], ["round glasses with wooden frame, deep scratches", "iron pliers black", "", ""])
            self.assertEqual((p["scenes"][2]["actors"][0], p["scenes"][2]["show_move"]), ({"x": 0, "face": "Fear", "face2": "none"}, "none"))
            self.assertEqual(p["names"], {"round glasses with wooden frame, deep scratches": "glasses, deep scratches", "iron pliers black": "pliers"})
            broken = plan()
            broken["scenes"][1]["show_move"] = "none"
            self.assertEqual(cp.drawable(broken, texts, lambda m: None)["scenes"][1]["show_move"], "break")
            chat.reset_mock()
            cp.drawable(p, texts)
            chat.assert_not_called()                                  # einmal pro Plan
            shown = [s["show"] for s in cp.drawable(plan(False), texts, lambda m: None)["scenes"]]
            self.assertEqual(shown[1:], ["iron pliers black"] * 3)            # Erklärvideo: voriges Ding bleibt
        with mock.patch.object(llm, "chat", side_effect=llm.LLMError("aus")):
            p = cp.drawable(plan(), texts, lambda m: None)
            self.assertEqual(([s["show"] for s in p["scenes"]], p.get("drawable")), ([""] * 4, None))    # nie Deutsch ans Bild-Modell

    def test_important_things_first(self):
        rows = [("lens", 1), ("coin", 1), ("mud bicycle", 1), ("market stall", 1), ("mud bicycle", 1), ("cow", 0)]
        plan = {"scenes": [{"show": w, "actors": [1] * n} for w, n in rows]}
        self.assertEqual(things.ranked(plan)[:2], ["mud bicycle", "cow"])
        self.assertEqual(sorted(things.ranked(plan)), sorted(things.wanted(plan)))

    def test_time_budget_and_remaining_time(self):
        plan = {"scenes": [{"show": f"{w} box", "actors": []} for w in "abcdefghijklmnopqrst"[1:]] + [{"show": "box", "actors": []}]}
        cfg = {"global": {"draw_things": True, "comfy": {"url": "http://127.0.0.1:9", "dir": "/gibt/es/nicht"}}}
        for seconds, count, shown in ((22, 9, 9), (2, 20, 20)):
            clock, said, log = [1000.0], [], []

            def fake(flow, values, out, timeout, tick):
                clock[0] += seconds
                tick()
                ring("white").save(out, "PNG")
            with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need", mock.MagicMock()), \
                    mock.patch.object(things.time, "time", lambda: clock[0]), \
                    mock.patch.object(things, "_has_model", return_value=True), mock.patch.object(visuals, "comfy_run", side_effect=fake) as run:
                images = things.draw(plan, "knete", cfg, tmp, log.append, lambda label, part: said.append((label, part)))
            self.assertEqual(run.call_count, count)
            self.assertEqual(len(images), shown)
            self.assertTrue(any("noch etwa" in s or "noch unter" in s for s, _ in said))
            self.assertEqual([p for _, p in said if not 0 <= p < 1], [])

    def test_the_better_draft_wins_and_wrong_ones_stay_out(self):
        plan = {"scenes": [{"show": w, "actors": []} for w in ("black iron pliers", "long thin glass rod", "heap of coal")],
                "names": {"black iron pliers": "pliers", "long thin glass rod": "glass tube", "heap of coal": "heap of coal"}}
        cfg = {"global": {"draw_things": True, "comfy": {"url": "http://127.0.0.1:9", "dir": "/gibt/es/nicht"}}}
        drawn = []

        def fake(flow, values, out, timeout, tick):
            drawn.append(values["%PROMPT%"].split(",")[0])
            ring("white").save(out, "PNG")

        def chat(system, user, images=(), **kw):
            if images:
                self.assertTrue(images[0].startswith(b"\x89PNG"))
                if "A or B" in user:
                    return "A"
                self.assertIn("What single object", user)     # die Frage, nicht die Beschreibung des Stils
                self.assertNotIn("pliers", user)              # soll nicht wissen, was bestellt war
                return "a red ring."
            rows = [line.split(" | ") for line in user.splitlines()]
            self.assertEqual({r[2] for r in rows}, {"a red ring"})
            seen = {}
            for n, name, _ in rows:
                seen.setdefault(name, []).append(n)
            good = {seen["pliers"][1], seen["heap of coal"][0]}      # Zange zweiter Entwurf, Röhre keiner, Kohle hat nur einen
            return "\n".join(f"{r[0]} | {9 if r[0] in good else 1}" for r in rows)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(comfy, "need", mock.MagicMock()), \
                mock.patch.object(llm, "can_see", return_value=True), mock.patch.object(llm, "chat", side_effect=chat) as ask, \
                mock.patch.object(things, "_has_model", return_value=True), mock.patch.object(visuals, "comfy_run", side_effect=fake):
            images = things.draw(plan, "knete", cfg, tmp, lambda m: None)
            self.assertEqual(sorted(images), ["black iron pliers", "heap of coal"])
            self.assertEqual(sorted(drawn), ["black iron pliers", "glass tube", "heap of coal", "long thin glass rod", "pliers"])
            self.assertEqual(sorted(things.draw(plan, "knete", cfg, tmp, lambda m: None)), sorted(images))
            self.assertEqual((len(drawn), ask.call_count), (5, 9))                      # Unbrauchbares nicht jedes Mal neu versuchen
            self.assertEqual({f.rsplit(".", 1)[1] for f in os.listdir(os.path.join(tmp, "cache", "things"))}, {"png", "no"})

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
