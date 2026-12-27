"""python -m unittest tests.test_clips"""
import json
import os
import re
import tempfile
import unittest
from unittest import mock

from rvf import clips, comfy, llm, presets, setup, visuals

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAST = {"ich": {"species": "human"}, "zorp": {"species": "alien_green"}}

MEMORY = clips.memory


def scene(start, end, weight=0, **kw):
    return {"start": start, "end": end, "weight": weight, "motion": "the person jumps", "actors": [], "setting": "kitchen", "word": "RUMS!", "bubble": "Hallo", **kw}


class Clips(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(setup, "STATE_FILE", os.path.join(self.tmp.name, "state.json"))
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(clips, "memory", side_effect=lambda: self.ram)
        p.start()
        self.addCleanup(p.stop)
        self.ram = (40, 64)
        self.cfg = {"global": {"comfy": {"url": "http://127.0.0.1:9", "dir": self.tmp.name},
                               "clip_workflows": [os.path.join(BASE, f) for f in clips.FLOWS]}}

    def test_choice(self):
        self.assertEqual(clips.choice(None), ("figures", 3))
        self.assertEqual(clips.choice({"motion": "mixed", "clips": "99"}), ("mixed", 10))
        self.assertEqual(clips.choice({"motion": "quatsch", "clips": "x"}), ("figures", 3))

    def test_mixed_takes_the_start_and_the_big_moments(self):
        sc = [scene(0, 4), scene(4, 8, 9), scene(8, 9, 10), scene(9, 13, 3), scene(13, 17, 8), scene(17, 21, 1)]
        self.assertEqual(clips.pick(sc, "mixed", 3), [0, 1, 4])
        self.assertEqual(clips.pick(sc, "mixed", 1), [0])
        self.assertEqual(clips.pick(sc, "clips", 1), [0, 1, 3, 4, 5])      # eine Sekunde ist zu kurz
        self.assertEqual(clips.pick(sc, "figures", 3), [])

    def test_pieces_cover_the_scene(self):
        for sec in (1.2, 3, 5, 6, 6.2, 13):
            got = clips.pieces(sec)
            self.assertAlmostEqual(sum(s for s, _ in got), sec)
            for s, frames in got:
                self.assertTrue(frames % 4 == 1 and frames <= 81 and frames / 16 >= s / 1.2001, (sec, frames))
        self.assertEqual([len(clips.pieces(s)) for s in (5, 6, 7)], [1, 1, 2])

    def test_size(self):
        self.assertEqual(clips.size(1080, 1920), (480, 848))
        for w, h in ((1080, 1350), (1080, 1080), (1920, 1080)):
            a, b = clips.size(w, h)
            self.assertTrue(a % 16 == b % 16 == 0 and abs(a / b - w / h) < 0.03)

    def test_describe(self):
        plan = {"cast": CAST, "scenes": [
            {"first_sentence": 0, "last_sentence": 0, "item": "none", "actors": [{"id": "ich", "face": "Calm", "face2": "Rage", "anim": "shake"}]},
            {"first_sentence": 1, "last_sentence": 1, "item": "none", "show": "space rocket", "show_move": "launch", "actors": [{"id": "zorp", "face": "Awe"}]}]}
        with mock.patch.object(llm, "chat", return_value="1 | 4 | the man **slams** the door\nunsinn\n9 | 3 | gibt es nicht"):
            self.assertTrue(clips.describe(plan, ["Titel", "Satz"], lambda m: None))
        a, b = plan["scenes"]
        self.assertEqual((a["weight"], a["motion"]), (4, "the man slams the door"))
        self.assertIn("green alien stares in amazement; the space rocket lifts off", b["motion"])      # fehlende Zeile: aus dem Szenenplan
        with mock.patch.object(llm, "chat") as chat:
            self.assertFalse(clips.describe(plan, ["Titel", "Satz"], lambda m: None))
            chat.assert_not_called()

    def test_without_language_model(self):
        plan = {"cast": CAST, "scenes": [{"first_sentence": 0, "last_sentence": 0, "actors": [{"id": "ich", "face": "Calm", "face2": "Rage", "anim": "shake"}]}]}
        with mock.patch.object(llm, "chat", side_effect=llm.LLMError("aus")):
            self.assertFalse(clips.describe(plan, ["Titel"], lambda m: None))
        self.assertEqual(plan["scenes"][0]["motion"], "the person trembles, looks calm, then suddenly rages")
        self.assertNotIn("motions", plan)

    def test_missing_model_is_told_before_the_start(self):
        clips.check(self.cfg, {"motion": "figures"})
        with self.assertRaisesRegex(RuntimeError, "ComfyUI und das Modell .* 38 GB"):
            clips.check(self.cfg, {"motion": "mixed"})
        open(os.path.join(self.tmp.name, "main.py"), "w").close()
        os.makedirs(os.path.join(self.tmp.name, "comfy"), exist_ok=True)
        with mock.patch.object(setup, "comfy_code", return_value=self.tmp.name):
            for sub, path, _, _ in setup.MODELS["wan14"]["files"]:
                os.makedirs(os.path.join(self.tmp.name, "models", sub), exist_ok=True)
                open(os.path.join(self.tmp.name, "models", sub, os.path.basename(path)), "w").close()
            clips.check(self.cfg, {"motion": "clips"})

    def test_workflow_uses_the_files_of_the_setup_page(self):
        text = ""
        for path in self.cfg["global"]["clip_workflows"]:
            with open(path, encoding="utf-8") as f:
                text += f.read()
                f.seek(0)
                flow = json.load(f)
            for node in flow.values():
                for v in node["inputs"].values():
                    if isinstance(v, list):
                        self.assertIn(v[0], flow)
            self.assertEqual(sum(n["class_type"] == "UNETLoader" for n in flow.values()), 1)      # nie beide großen Modelle zusammen
        self.assertEqual(set(re.findall(r'"([^"]+\.safetensors)"', text)), {os.path.basename(f[1]) for f in setup.MODELS["wan14"]["files"]})

    def run_make(self, run, picked=(0, 1)):
        """Rechnet mit nachgemachtem ComfyUI. -> (Ergebnis, Protokoll, Aufrufe von comfy.need)"""
        props = {"width": 1080, "height": 1920, "scenes": [scene(0, 4), scene(4, 12)], "captions": True}
        folder, log = os.path.join(self.tmp.name, "job"), []
        os.makedirs(folder, exist_ok=True)

        def stills(data):
            self.assertTrue(data["plain"] and not data["captions"] and not any(s["word"] or s["bubble"] for s in data["scenes"]))
            for s in data["stills"]:
                with open(s["out"], "w") as f:
                    f.write(str(s["at"]))

        def last(clip, out):
            with open(out, "w") as f:
                f.write("letztes Bild von " + clip)
        with mock.patch.object(comfy, "need") as need, mock.patch.object(visuals, "_comfy_upload", side_effect=lambda p, n: n), \
                mock.patch.object(visuals, "comfy_run", side_effect=run), mock.patch.object(clips, "_last_frame", side_effect=last), mock.patch.object(clips, "_unload"):
            need.return_value.__exit__.return_value = False
            return clips.make(props, list(picked), "cartoon", self.cfg, self.tmp.name, folder, "jobs/x", stills, log.append), log, need

    @staticmethod
    def write(flow, values, out, **kw):
        with open(out, "wb") as f:
            f.write(b"clip")

    def test_make_and_cache(self):
        out, _, need = self.run_make(self.write)
        self.assertEqual([(c["scene"], c["start"], c["end"]) for c in out], [(0, 0, 4), (1, 4, 8), (1, 8, 12)])
        self.assertEqual(need.call_count, 1)
        self.assertGreaterEqual(need.call_args[0][0]["global"]["comfy"]["min_free_gb"], 13)
        self.assertTrue(clips.rate()[1] or setup.load_state()["clip_rate"] == 0)
        again, _, need = self.run_make(mock.Mock(side_effect=AssertionError("schon gerechnet")))
        self.assertEqual(again, out)
        need.assert_not_called()

    def test_one_failure_shows_the_figures(self):
        calls = []

        def run(flow, values, out, **kw):
            calls.append(1)
            if len(calls) == 6:         # zweites Stück der langen Szene
                raise RuntimeError("Speicher voll")
            self.write(flow, values, out)
        out, log, _ = self.run_make(run)
        self.assertEqual([c["scene"] for c in out], [0])         # keine halbe Szene
        self.assertTrue(any("zeigen stattdessen die Figuren" in x for x in log))

    def test_no_clip_at_all_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "Speicher voll"):
            self.run_make(mock.Mock(side_effect=RuntimeError("Speicher voll")))

    def test_one_model_after_the_other(self):
        order = []

        def run(flow, values, out, **kw):
            order.append((flow[-6], "%LATENT%" in values))
            self.write(flow, values, out)
        self.run_make(run)
        self.assertEqual(order, [("1", False), ("1", False), ("2", True), ("2", True), ("1", False), ("2", True)])

    def test_too_little_memory(self):
        self.ram = (10, 32)
        with self.assertRaisesRegex(RuntimeError, "zu wenig Arbeitsspeicher frei: 10 GB von etwa 24 GB"):
            clips.enough_ram(self.cfg)
        run = mock.Mock()
        with self.assertRaisesRegex(RuntimeError, "zu wenig Arbeitsspeicher"):
            self.run_make(run)
        run.assert_not_called()

    def test_memory_runs_out_while_working(self):
        def run(flow, values, out, tick, **kw):
            if flow[-6] == "2" and "%LATENT%" in values and os.path.exists(os.path.join(self.tmp.name, "cache", "clips")) and len(os.listdir(os.path.join(self.tmp.name, "cache", "clips"))) == 1:
                self.ram = (2, 32)
            tick()
            self.write(flow, values, out)
        out, log, _ = self.run_make(run)
        self.assertEqual([c["scene"] for c in out], [0])
        self.assertTrue(any("Arbeitsspeicher ist fast voll" in x for x in log))

    def test_memory_is_readable(self):
        free, total = MEMORY()
        self.assertTrue(0 < free <= total)

    def test_cancel_goes_through(self):
        class Stop(Exception):
            pass
        with self.assertRaises(Stop):
            self.run_make(mock.Mock(side_effect=Stop()))

    def test_presets_keep_the_choice(self):
        p = presets.get(self.tmp.name, presets.BUILTIN[0]["id"])
        self.assertEqual((p["motion"], p["clips"]), ("figures", 3))
        p = presets.adjust(p, {"motion": "mixed", "clips": 5})
        self.assertEqual((p["motion"], p["clips"]), ("mixed", 5))

    def test_estimate(self):
        self.assertEqual(clips.extra_seconds({}, 1, 60), 0)
        self.assertEqual(clips.extra_seconds({"motion": "mixed", "clips": 3}, 2, 120), 24 * clips.RATE + 120)
        self.assertEqual(clips.extra_seconds({"motion": "clips"}, 1, 60), 60 * clips.RATE + 60)
        setup.save_state(clip_rate=10)
        self.assertEqual(clips.rate(), (10.0, True))


if __name__ == "__main__":
    unittest.main()
