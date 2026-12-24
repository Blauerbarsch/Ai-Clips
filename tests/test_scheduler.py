"""python -m pytest tests/test_scheduler.py – Uhr, Grafikkarte und Aufträge sind nachgestellt, es wird nichts gerendert."""
import datetime as dt
import os
import time

import pytest

from rvf import comfy, jobs, lang as langs, llm, ollama_service, pcstate, scheduler

STORIES = {f"s{i}-{la}": {"title": f"Titel {i}", "body": "Wort " * 160, "lang": la, "profile": "drama" if i % 2 else "tifu"}
           for i in range(4) for la in ("de", "en")}
NIGHT = [{"days": [0, 1, 2, 3, 4, 5, 6], "start": "02:00", "end": "06:00"}]
ALL = [0, 1, 2, 3, 4, 5, 6]
LIB = {"kind": "library", "language": "de"}


class World:
    """Ein PC mit stellbarer Uhr. Jedes Video dauert `took` Sekunden."""

    def __init__(self, path):
        self.path, self.t, self.took, self.jobs, self.log = str(path / "planer.json"), 0, 600, {}, []
        self.free = {"ok": True, "text": "frei"}
        self.fail, self.other, self.asked = False, False, []
        self.at("2026-12-23T20:00")
        self.boot()

    def at(self, text):
        self.t = scheduler.ts(dt.datetime.fromisoformat(text))

    def boot(self):
        self.s = scheduler.Scheduler(self.path, STORIES, lambda: [{"id": "p", "name": "Preset P", "part_seconds": 60, "parts": 1}],
                                     self.submit, lambda: self.other or any(j["status"] == "läuft" for j in self.jobs.values()),
                                     gate=self.gate, now=lambda: self.t)

    def gate(self, settings, need_model):
        self.asked.append(need_model)
        return self.free

    def submit(self, params):
        jid = f"j{len(self.jobs)}"
        self.jobs[jid] = {"status": "läuft", "params": {"body": "Wort " * 160, **params}, "started": self.t}
        self.log.append((scheduler.iso(self.t), params["planned"]))
        return jid

    def run(self, until):
        end = scheduler.ts(dt.datetime.fromisoformat(until))
        while self.t < end:
            for jid, j in self.jobs.items():
                if j["status"] == "läuft" and self.t >= j["started"] + self.took:
                    j.update(status="Fehler" if self.fail else "fertig", finished=self.t, error="kaputt" if self.fail else "")
                    self.s.finished(jid, j)
            self.t += self.s.tick()

    def add(self, at, **kw):
        return self.s.save({"at": at, "source": LIB, **kw})

    def items(self, day, days=1):
        return self.s.view(dt.date.fromisoformat(day), days)["items"]

    def starts(self):
        return [x[0] for x in self.log]


@pytest.fixture
def w(tmp_path, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    if hasattr(time, "tzset"):
        time.tzset()
    monkeypatch.setattr(pcstate, "keep_awake", lambda: None)
    monkeypatch.setattr(pcstate, "set_wake", lambda t: "")
    yield World(tmp_path)
    monkeypatch.undo()
    if hasattr(time, "tzset"):
        time.tzset()


def test_viele_videos_nacheinander_ab_uhrzeit(w):
    w.add("2026-12-24T02:00", count=3)
    w.run("2026-12-24T01:59")
    assert not w.log
    w.run("2026-12-24T04:00")
    assert len(w.log) == 3 and w.starts()[0] == "2026-12-24T02:00"
    assert w.items("2026-12-24")[0]["status"] == "done"
    assert len({j["params"]["story_id"] for j in w.jobs.values()}) == 3      # keine Story doppelt


def test_fenster_zu_rest_am_naechsten_tag(w):
    w.s.set({"windows": NIGHT})
    w.took = 3600
    w.s.data["history"] = [{"visual": "cartoon", "quality": "1080p", "writes": False, "speech": 60, "took": 3600}] * 2
    w.add("2026-12-24T02:00", count=6)
    it = w.items("2026-12-24")[0]
    assert "Der Rest folgt" in it["warnings"][-1]
    w.run("2026-12-24T12:00")
    assert len(w.log) in (3, 4)          # je nach Schätzung passt das vierte gerade noch
    assert all("02:00" <= s[11:] < "06:00" for s in w.starts())
    n = len(w.log)
    assert w.s.state["kind"] == "waiting" and "morgen um 02:00" in w.s.state["text"]
    w.run("2026-12-25T12:00")
    assert len(w.log) == 6 and w.starts()[n].startswith("2026-12-25T02:0")


def test_video_das_nicht_mehr_passt_beginnt_nicht(w):
    w.s.set({"windows": [{"days": ALL, "start": "22:00", "end": "23:00"}]})
    w.s.data["history"] = [{"visual": "cartoon", "quality": "1080p", "writes": False, "speech": 60, "took": 1300}] * 2
    w.took = 1300
    w.add("2026-12-23T22:00", count=3)
    w.run("2026-12-24T12:00")
    assert len(w.log) == 2


def test_fenster_ueber_mitternacht_und_wochentag():
    os.environ["TZ"] = "Europe/Berlin"
    t = lambda s: scheduler.ts(dt.datetime.fromisoformat(s))
    # nur Donnerstag (24.12.) ab 22 Uhr bis Freitag 6 Uhr
    s = scheduler.Spans([{"days": [3], "start": "22:00", "end": "06:00"}], t("2026-12-23T12:00"), t("2026-12-28T00:00"))
    assert not s.at(t("2026-12-24T05:00")) and s.at(t("2026-12-25T05:00")) and not s.at(t("2026-12-25T23:00"))


def test_karte_belegt_wartet_mit_grund_und_beendet_nichts(w):
    w.add("2026-12-24T02:00")
    w.free = {"ok": False, "text": "Der Spielmodus ist an."}
    w.run("2026-12-24T05:00")
    assert not w.log and w.s.state == {"kind": "waiting", "text": "Der Spielmodus ist an."}
    w.free = {"ok": True, "text": "frei"}
    w.run("2026-12-24T05:05")
    assert len(w.log) == 1 and w.asked[-1] is False      # Sammlung braucht kein Sprachmodell


def test_eigener_auftrag_geht_vor(w):
    w.add("2026-12-24T02:00")
    w.other = True
    w.run("2026-12-24T03:00")
    assert not w.log and "laufende Auftrag" in w.s.state["text"]


@pytest.mark.parametrize("policy,status,videos", [("ask", "missed", 0), ("run", "done", 2), ("skip", "skipped", 0)])
def test_verpasst(w, policy, status, videos):
    w.s.set({"missed": policy})
    w.add("2026-12-24T02:00", count=2)
    w.run("2026-12-23T21:00")
    w.at("2026-12-24T09:00")                              # PC war aus
    w.boot()
    w.run("2026-12-24T10:00")
    assert w.items("2026-12-24")[0]["status"] == status and len(w.log) == videos
    if policy == "ask":
        assert len(w.s.view(dt.date(2026, 12, 24), 1)["missed"]) == 1
        w.s.resume(w.items("2026-12-24")[0]["key"])
        w.run("2026-12-24T11:00")
        assert len(w.log) == 2


def test_serie_nach_urlaub_holt_nur_einen_tag_nach(w):
    w.s.set({"missed": "run"})
    w.add("2026-12-24T02:00", repeat="daily")
    w.run("2026-12-23T21:00")
    w.at("2026-12-29T09:00")
    w.boot()
    w.run("2026-12-29T12:00")
    assert len(w.log) == 1 and w.log[0][1].endswith("2026-12-29")


def test_kurz_im_fenster_aus_ist_nicht_verpasst(w):
    w.s.set({"windows": NIGHT})
    w.add("2026-12-24T02:00")
    w.run("2026-12-24T01:30")
    w.at("2026-12-24T03:30")
    w.run("2026-12-24T04:00")
    assert len(w.log) == 1


def test_neustart_mitten_im_video(w):
    w.add("2026-12-24T02:00", count=2)
    w.run("2026-12-24T02:05")
    assert len(w.log) == 1
    w.jobs["j0"]["status"] = "abgebrochen"                # so lädt webui.py ihn nach dem Neustart
    w.boot()
    w.s._loop = lambda: None
    w.s.start(w.jobs)
    w.run("2026-12-24T03:00")
    assert len(w.log) == 3 and w.items("2026-12-24")[0]["done"] == 2


def test_zeitumstellung(w):
    # 28.3.2027: 2:30 Uhr gibt es nicht. 31.10.2027: 2:30 Uhr gibt es zweimal.
    w.at("2027-03-27T12:00")
    w.add("2027-03-27T14:30", repeat="daily", until="2027-03-29")
    w.add("2027-03-28T02:30", repeat="daily", until="2027-03-29")
    w.run("2027-03-30T00:00")
    assert w.starts() == ["2027-03-27T14:30", "2027-03-28T03:30", "2027-03-28T14:30", "2027-03-29T02:30", "2027-03-29T14:30"]
    w.log.clear()
    w.at("2027-10-30T20:00")
    w.boot()
    w.add("2027-10-31T02:30", repeat="daily", until="2027-11-01")
    w.run("2027-11-02T00:00")
    assert w.starts() == ["2027-10-31T02:30", "2027-11-01T02:30"]


def test_verschieben_pausieren_ueberspringen_loeschen(w):
    e = w.add("2026-12-24T02:00", repeat="weekly", days=[3, 4])
    a, b = f"{e['id']}/2026-12-24", f"{e['id']}/2026-12-25"
    w.s.move(a, "2026-12-26T10:15")
    assert [i["at"] for i in w.items("2026-12-24", 7)] == ["2026-12-25T02:00", "2026-12-26T10:15"]
    w.s.skip(b)
    assert w.items("2026-12-25")[0]["status"] == "skipped"
    w.s.pause(e["id"], True)
    w.run("2026-12-26T12:00")
    assert not w.log and not w.s.upcoming()
    w.s.pause(e["id"], False)
    assert w.s.upcoming()
    w.s.delete(e["id"])
    assert not w.items("2026-12-24", 7) and not w.s.upcoming()


def test_pause_fuer_alles(w):
    w.add("2026-12-24T02:00")
    w.s.set({"paused": True})
    w.run("2026-12-24T03:00")
    assert not w.log and w.s.state["kind"] == "paused"


def test_zwei_fehler_halten_an(w):
    w.fail = True
    w.add("2026-12-24T02:00", count=10)
    w.run("2026-12-24T12:00")
    v = w.s.view(dt.date(2026, 12, 24), 1)
    assert len(w.log) == 2 and v["missed"][0]["status"] == "halted" and v["missed"][0]["error"] == "kaputt"


def test_heute_schon_vorbei_beginnt_die_serie_morgen(w):
    w.add("2026-12-23T02:00", repeat="daily")
    w.run("2026-12-23T23:00")
    assert not w.log
    with pytest.raises(scheduler.PlanError):
        w.add("2026-12-23T02:00")


def test_vorschau_warnt(w):
    w.s.set({"windows": NIGHT})
    p = w.s.preview({"at": "2026-12-24T14:00", "count": 1, "source": LIB})
    assert "kein Zeitfenster offen" in p["warnings"][0] and p["start"] == "2026-12-25T02:00"
    w.add("2026-12-25T02:00", count=5)
    p = w.s.preview({"at": "2026-12-25T02:10", "source": LIB})
    assert "Davor laufen" in p["warnings"][0]
    assert not w.s.preview({"at": "2026-12-24T02:00", "source": LIB})["warnings"]
    assert len(w.s.data["entries"]) == 1                    # Vorschau speichert nichts


def test_preset_schreibt_erst_im_auftrag(w):
    w.add("2026-12-24T02:00", source={"kind": "preset", "preset": "p"})
    w.run("2026-12-24T02:05")
    p = w.jobs["j0"]["params"]
    assert p["make"]["preset"] == "p" and p["make"]["topic"] == "" and p["make"]["language"] == "de" and p["title"] == "Preset P" and w.asked[-1] is True


def test_preset_mit_eigenen_einstellungen(w):
    own = {"parts": "2", "part_seconds": "45", "visual": "stick"}
    w.add("2026-12-24T02:00", source={"kind": "preset", "preset": "p", "settings": own})
    w.run("2026-12-24T02:05")
    got = w.jobs["j0"]["params"]["make"]["settings"]
    assert (got["parts"], got["part_seconds"], got["visual"]) == ("2", 45, "stick") and "captions" not in got
    assert w.s._speech(w.s._source({"kind": "preset", "preset": "p", "settings": own})) == 90
    assert w.s._speech(w.s._source({"kind": "preset", "preset": "p", "settings": {"parts": "auto", "part_seconds": 30}})) == 60


def full():
    fmt = next(f for f in jobs.FORMATS if not f.startswith("9:16"))
    voice = next(v for v, x in langs.VOICES.items() if "de" in x["langs"])
    return {"visual": "stick", "format": fmt, "quality": "720p", "parts": "3", "part_seconds": "45", "voice": voice, "speed": "1.3", "captions": False}


def test_alle_einstellungen_kommen_im_auftrag_an(w):
    s = full()
    w.add("2026-12-24T02:00", source={**LIB, "settings": s})
    w.add("2026-12-24T03:00", source={"kind": "preset", "preset": "p", "topic": "Joghurt", "language": "de", "settings": {**s, "profile": "drama"}})
    w.add("2026-12-24T04:00", source={"kind": "own", "params": {"story": "T\nText", "language": "de", "profile": "tifu", **s}})
    w.run("2026-12-24T05:00")
    want = {**s, "part_seconds": 45, "speed": 1.3}
    a, b, c = (w.jobs[f"j{i}"]["params"] for i in range(3))
    for got in (a, b["make"]["settings"], c):
        assert {k: got[k] for k in want} == want
    assert b["make"]["settings"]["profile"] == "drama" and b["make"]["topic"] == "Joghurt" and b["title"] == "Preset P: Joghurt"
    assert a["profile"] in ("drama", "tifu") and c["profile"] == "tifu"


def test_falsche_einstellungen_werden_abgelehnt(w):
    english = next(v for v, x in langs.VOICES.items() if "de" not in x["langs"])
    for bad in ({"visual": "weg"}, {"format": "x"}, {"quality": "9p"}, {"voice": "x"}, {"voice": english}, {"parts": "11"}, {"part_seconds": 5},
                {"speed": "schnell"}, {"speed": 9}):
        with pytest.raises(scheduler.PlanError):
            w.add("2026-12-24T02:00", source={**LIB, "settings": bad})
    w.s.has_voice = lambda lang, voice="": not voice
    w.add("2026-12-24T02:00")
    with pytest.raises(scheduler.PlanError, match="noch nicht geladen"):
        w.add("2026-12-24T02:00", source={**LIB, "settings": full()})


def test_alte_termine_laufen_weiter(w):
    w.add("2026-12-24T02:00")
    w.s.data["entries"][0]["source"] = {**LIB, "profile": "", "visual": "stick", "format": "", "quality": "720p"}
    w.s._save()
    w.boot()
    w.run("2026-12-24T02:05")
    assert (w.jobs["j0"]["params"]["visual"], w.jobs["j0"]["params"]["quality"]) == ("stick", "720p")


def test_schaetzung_lernt(w):
    src = w.s._source({**LIB, "settings": {"visual": "cartoon", "quality": "1080p"}})
    before, n = w.s.estimate(src)
    assert n == 0
    w.add("2026-12-24T02:00", count=2)
    w.took = 100
    w.run("2026-12-24T03:00")
    after, n = w.s.estimate(src)
    assert n == 2 and 95 < after < 130 and after < before


def test_eingaben(w):
    for bad in ({"at": "quatsch"}, {"at": "2026-12-24T02:00", "count": 0}, {"at": "2026-12-24T02:00", "repeat": "weekly"},
                {"at": "2026-12-24T02:00", "source": {"kind": "own", "params": {"story": "A\nb"}}, "count": 2},
                {"at": "2026-12-24T02:00", "source": {"kind": "preset", "preset": "weg"}},
                {"at": "2026-12-24T02:00", "repeat": "daily", "until": "2026-12-01"}):
        with pytest.raises(scheduler.PlanError):
            w.s.save({"source": LIB, **bad})
    for bad in ({"windows": [{"days": [], "start": "02:00", "end": "06:00"}]}, {"missed": "x"}, {"max_util": "viel"},
                {"windows": [{"days": [1], "start": "25:00", "end": "06:00"}]}):
        with pytest.raises(scheduler.PlanError):
            w.s.set(bad)


def test_defekte_datei_wird_beiseitegelegt(w):
    with open(w.path, "w") as f:
        f.write("{kaputt")
    w.boot()
    assert not w.s.data["entries"] and any("defekt" in f for f in os.listdir(os.path.dirname(w.path)))


# ---------------------------------------------------------------- Grafikkarte und Rechner
@pytest.mark.parametrize("gpu,model,ok,text", [
    ({"free_gb": 13.4, "util": 0}, False, True, "frei"),
    ({"free_gb": 13.4, "util": 87}, False, False, "87 %"),
    ({"free_gb": 2.0, "util": 0}, False, False, "Unreal"),
    ({"free_gb": 6.0, "util": 0}, True, False, "8 GB"),
    ({"free_gb": 6.0, "util": 0}, False, True, "frei"),
])
def test_grafikkarte(monkeypatch, tmp_path, gpu, model, ok, text):
    monkeypatch.setattr(ollama_service, "GAME_FILE", str(tmp_path / "spielmodus"))
    monkeypatch.setattr(comfy, "_smi", lambda: ["nvidia-smi"])
    monkeypatch.setattr(comfy, "gpu", lambda: {"ok": True, "users": [{"name": "Unreal", "gb": 12.0}], **gpu})
    monkeypatch.setattr(llm, "is_local", lambda: True)
    monkeypatch.setattr(pcstate, "_model_loaded", lambda: False)
    g = pcstate.gate(scheduler.DEFAULTS, model)
    assert g["ok"] is ok and text in g["text"]
    (tmp_path / "spielmodus").write_text("auto")
    assert "Spielmodus" in pcstate.gate(scheduler.DEFAULTS)["text"]


def test_nvidia_smi_lesen(monkeypatch, tmp_path):
    smi = tmp_path / "nvidia-smi"
    smi.write_text('#!/bin/sh\ncase "$1" in *gpu=*) echo "2682, 16376, 7";; *) echo "12, steam, 300";; esac\n')
    smi.chmod(0o755)
    monkeypatch.setattr(comfy, "_smi", lambda: [str(smi)])
    g = comfy.gpu()
    assert g["ok"] and g["util"] == 7 and g["free_gb"] == 13.4


def test_modell_schon_geladen(monkeypatch):
    monkeypatch.setattr(llm, "get_json", lambda url: {"models": [{"name": llm.settings()["model"]}]})
    assert pcstate._model_loaded()


@pytest.mark.skipif(os.name == "nt", reason="nur Linux")
def test_autostart(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(pcstate, "_box", lambda: "ubuntu")
    assert not pcstate.autostart()
    pcstate.set_autostart("/home/a b/ai-clips", True)
    text = open(pcstate._autostart_file()).read()
    assert pcstate.autostart() and 'Exec=distrobox enter ubuntu -- "/home/a b/ai-clips/start.sh" --no-browser' in text
    pcstate.set_autostart("/home/a b/ai-clips", False)
    assert not pcstate.autostart()
