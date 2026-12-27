"""Planer: Videos Tage im Voraus mit Uhrzeit einplanen. Oberfläche dazu: rvf/scheduler_ui.js

Begriffe
  Eintrag   was geplant ist: Uhrzeit, Anzahl, Quelle, einmalig oder als Serie (täglich, bestimmte Wochentage)
  Termin    ein Tag eines Eintrags. Sein Stand (wie viele Videos fertig sind) steht in runs[key].
  Fenster   erlaubte Zeiten. Ohne Fenster ist immer erlaubt. Ist das Fenster zu, wartet der Rest auf das nächste.

Uhrzeiten werden als Ortszeit gespeichert ("2026-12-24T02:00"), nie als feste Sekundenzahl. Dadurch bleibt 2 Uhr auch
nach der Zeitumstellung 2 Uhr, und ein Termin läuft in der doppelten Stunde im Herbst nur einmal.

Es läuft immer nur ein Video. Der Planer gibt das nächste erst in die Warteschlange, wenn nichts anderes läuft, das Fenster
offen und die Grafikkarte frei ist (rvf/pcstate.py). Alles steht in stories/planer.json und übersteht Neustarts.
"""
import copy
import datetime as dt
import json
import os
import random
import statistics
import threading
import time
import traceback
import uuid

from . import clips, jobs, lang as langs, pcstate, storygen, styles, textproc

DEFAULTS = {"paused": False, "windows": [], "gpu": True, "max_util": 30, "min_free": 4, "game": True,
            "missed": "ask", "wake": False}
RATIO = 4.0                  # Rechenzeit je gesprochener Sekunde, solange es noch keine Erfahrungswerte gibt
FILM_RATIO = 8          # Stil „Film“, geschätzt, bis die ersten Videos fertig sind
WRITE_SECONDS = 90           # Zuschlag, wenn das Sprachmodell die Story erst schreibt (nur ohne Erfahrungswerte)
GAP = 180                    # länger ohne Lebenszeichen: AI Clips war aus oder der PC im Ruhezustand
GRACE = 15 * 60              # so viel Verspätung gilt noch nicht als verpasst
KEEP_DAYS = 7                # so lange wartet ein unfertiger Serientermin, danach verfällt er
BREAK = 15                   # Pause zwischen zwei Videos
MAX_COUNT = 50
NAMES = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


class PlanError(RuntimeError):
    """Meldung, die so in der Oberfläche stehen darf."""


def ts(local):
    """Ortszeit (datetime ohne Zeitzone) -> Sekunden seit 1970. Übernimmt die Zeitumstellung des Rechners."""
    return local.timestamp()


def iso(t):
    return dt.datetime.fromtimestamp(t).strftime("%Y-%m-%dT%H:%M") if t is not None else None


def clock(t, now):
    """Uhrzeit für Sätze: „um 02:00 Uhr“, „morgen um 02:00 Uhr“, „am Montag, 28.12. um 02:00 Uhr“"""
    d = dt.datetime.fromtimestamp(t)
    days = (d.date() - dt.datetime.fromtimestamp(now).date()).days
    day = {0: "", 1: "morgen "}.get(days, f"am {NAMES[d.weekday()]}, {d.day}.{d.month}. ")
    return f"{day}um {d:%H:%M} Uhr"


def _hm(text):
    try:
        return dt.time.fromisoformat(str(text)).replace(second=0, microsecond=0, tzinfo=None)
    except ValueError:
        raise PlanError(f"„{text}“ ist keine gültige Uhrzeit.") from None


def _when(text):
    try:
        return dt.datetime.strptime(str(text)[:16], "%Y-%m-%dT%H:%M")
    except ValueError:
        raise PlanError("Datum oder Uhrzeit ist ungültig.") from None


def _day(text):
    try:
        return dt.date.fromisoformat(str(text))
    except ValueError:
        raise PlanError("Das Enddatum ist ungültig.") from None


def _int(value, lo, hi, name):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise PlanError(f"{name}: bitte eine Zahl eingeben.") from None
    if not lo <= n <= hi:
        raise PlanError(f"{name}: erlaubt sind {lo} bis {hi}.")
    return n


def _days(value):
    try:
        return sorted({int(d) for d in value or [] if 0 <= int(d) <= 6})
    except (TypeError, ValueError):
        raise PlanError("Unbekannter Wochentag.") from None


def _spoken(words, params):
    """Sprechdauer in Sekunden. Kommt aus dem Browser, deshalb kann das Tempo Text oder leer sein."""
    try:
        speed = float(params.get("speed") or 0) or None
    except (TypeError, ValueError):
        speed = None
    return words / storygen.words_per_second(params.get("language"), speed, params.get("voice"))


# ---------------------------------------------------------------- Zeitfenster
class Spans:
    """Offene Zeiten ab `start` als sortierte Liste (von, bis) in Sekunden. Berührende Fenster sind verbunden."""

    def __init__(self, windows, start, end):
        if not windows:
            self.list = [(float("-inf"), float("inf"))]
            return
        first, raw = dt.datetime.fromtimestamp(start).date() - dt.timedelta(days=1), []
        for k in range((dt.datetime.fromtimestamp(end).date() - first).days + 1):
            day = first + dt.timedelta(days=k)
            for w in windows:
                if day.weekday() in w["days"]:
                    a, b = _hm(w["start"]), _hm(w["end"])
                    raw.append((ts(dt.datetime.combine(day, a)),
                                ts(dt.datetime.combine(day + dt.timedelta(days=b <= a), b))))
        self.list = []
        for a, b in sorted(raw):
            if self.list and a <= self.list[-1][1]:
                self.list[-1] = (self.list[-1][0], max(b, self.list[-1][1]))
            elif b > a:
                self.list.append((a, b))

    def at(self, t):
        return next((s for s in self.list if s[0] <= t < s[1]), None)

    def next(self, t):
        """Fenster, das zur Zeit t offen ist, sonst das nächste."""
        return next((s for s in self.list if t < s[1]), None)

    def slot(self, t, est):
        """Frühester Beginn ab t für ein Video mit est Sekunden -> (Beginn, Fenster) oder None."""
        for s in self.list:
            if t < s[1]:
                begin = max(t, s[0])
                if fits(begin, est, s):
                    return begin, s
        return None


def fits(t, est, span):
    """Passt ein Video noch ins Fenster? Dauert es länger als jedes Fenster, darf es in der ersten Hälfte beginnen,
    sonst käme es nie an die Reihe."""
    a, b = span
    return t + est <= b or (est > b - a and t <= a + (b - a) / 2)


# ---------------------------------------------------------------- Planer
class Scheduler:
    """submit(params) -> Auftragsnummer; busy() -> läuft oder wartet schon ein Auftrag; blocked() -> Grund oder "";
    check_own(params) prüft einen Auftrag mit eigenem Text und wirft RuntimeError; has_voice(lang, voice): geladen?"""

    def __init__(self, path, stories=None, presets=lambda: [], submit=None, busy=lambda: False, blocked=lambda: "",
                 check_own=lambda p: p, has_voice=lambda lang, voice="": True, gate=pcstate.gate, now=time.time):
        self.path, self.stories, self.presets = path, stories or {}, presets
        self.submit, self.busy, self.blocked, self.check_own = submit, busy, blocked, check_own
        self.has_voice, self.gate, self.now = has_voice, gate, now
        self.lock, self.wakeup = threading.RLock(), threading.Event()
        self.state = {"kind": "idle", "text": ""}
        self.good = 0                # wie oft hintereinander die Grafikkarte frei war
        self.wake_error = ""
        self.data = {"settings": {}, "entries": [], "runs": {}, "history": [], "used": {}, "current": None, "alive": 0}
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    self.data.update(json.load(f))
            except ValueError:       # beschädigt: nicht überschreiben, sondern beiseitelegen
                os.replace(path, f"{path}.defekt-{int(now())}")
        self.data["settings"] = {**DEFAULTS, **self.data["settings"]}
        for e in self.data["entries"]:                            # Einträge aus der ersten Fassung kannten nur Stil, Format, Auflösung
            if e["source"]["kind"] != "own":
                e["source"].setdefault("settings", {k: e["source"].pop(k) for k in ("visual", "format", "quality") if k in e["source"]})

    # ------------------------------------------------ Speichern
    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def _changed(self):
        self._save()
        self.good = 0
        self.wakeup.set()

    @property
    def settings(self):
        return self.data["settings"]

    # ------------------------------------------------ Termine
    def _occ(self, e, date):
        key = f"{e['id']}/{date}"
        at = _when(e["moved"].get(str(date)) or f"{date}T{e['at'][11:]}")
        return {"key": key, "entry": e, "at": ts(at), "date": str(date)}

    def _occurrences(self, e, a, b):
        """Termine eines Eintrags, deren Beginn in [a, b) liegt."""
        if e["repeat"] == "once":
            o = {"key": e["id"] + "/once", "entry": e, "at": ts(_when(e["at"])), "date": "once"}
            return [o] if a <= o["at"] < b else []
        first = max(_when(e["at"]).date(), dt.datetime.fromtimestamp(a).date())
        last = dt.datetime.fromtimestamp(b).date()
        if e["until"]:
            last = min(last, _day(e["until"]))
        days = [first + dt.timedelta(days=k) for k in range((last - first).days + 1)]
        days = [d for d in days if (e["repeat"] == "daily" or d.weekday() in e["days"]) and str(d) not in e["moved"]]
        out = [self._occ(e, d) for d in days] + [self._occ(e, d) for d in e["moved"]]
        # Was schon vorbei war, als die Serie angelegt oder geändert wurde, zählt nicht
        return [o for o in out if a <= o["at"] < b and (o["at"] >= e["since"] - 60 or o["key"] in self.data["runs"])]

    def _run(self, key, create=False):
        blank = {"done": 0, "failed": 0, "cancelled": 0, "row": 0, "restarts": 0, "state": "", "error": "", "jobs": []}
        if create:
            return self.data["runs"].setdefault(key, blank)
        return self.data["runs"].get(key, blank)

    def _left(self, o):
        r = self._run(o["key"])
        return 0 if r["state"] else max(0, o["entry"]["count"] - r["done"] - r["failed"] - r["cancelled"])

    def _due(self, now):
        """Fällige Termine, der älteste zuerst."""
        out = []
        for e in self.data["entries"]:
            if not e["paused"]:
                lookback = float("-inf") if e["repeat"] == "once" else now - KEEP_DAYS * 86400
                out += [o for o in self._occurrences(e, max(lookback, 0), now + 1) if self._left(o)]
        return sorted(out, key=lambda o: o["at"])

    def _find(self, key):
        eid, _, date = str(key).partition("/")
        e = self._entry(eid)
        if e["repeat"] == "once":
            return {"key": e["id"] + "/once", "entry": e, "at": ts(_when(e["at"])), "date": "once"}
        return self._occ(e, _day(date))

    def _entry(self, eid):
        e = next((e for e in self.data["entries"] if e["id"] == eid), None)
        if not e:
            raise PlanError("Diesen Termin gibt es nicht mehr.")
        return e

    def upcoming(self):
        """Steht noch etwas an? Dann muss AI Clips weiterlaufen, auch wenn das Fenster zu ist."""
        with self.lock:
            if self.data["current"]:
                return True
            if self.settings["paused"]:
                return False
            now = self.now()
            return bool(self._due(now)) or any(
                self._left(o) for e in self.data["entries"] if not e["paused"]
                for o in self._occurrences(e, now, now + (8 * 86400 if e["repeat"] != "once" else 4e9 - now)))

    def turn(self):
        """Ist jetzt ein geplantes Video dran? Dann soll nichts anderes die Grafikkarte belegen."""
        with self.lock:
            if self.data["current"]:
                return True
            now = self.now()
            due = [] if self.settings["paused"] else self._due(now)
            return bool(due) and not self._time_reason(now, self.estimate(due[0]["entry"]["source"])[0])

    # ------------------------------------------------ Dauer schätzen
    def _library(self, src):
        out = [(k, s) for k, s in self.stories.items() if s.get("lang", "en") == src["language"]
               and (not src["profile"] or s["profile"] == src["profile"])]
        return out

    def _speech(self, src):
        """Gesprochene Sekunden eines Videos"""
        if src["kind"] == "own":
            return _spoken(textproc.count_words(src["params"]["story"]), src["params"])
        if src["kind"] == "library":
            lens = [textproc.count_words(s["body"]) for _, s in self._library(src)]
            return _spoken(statistics.mean(lens) if lens else 160, {**src["settings"], "language": src["language"]})
        p, own = next((p for p in self._presets() if p["id"] == src["preset"]), {}), src["settings"]
        if own.get("parts") != "auto":      # „auto“ teilt nur anders auf, die Länge bleibt die des Presets
            p = {**p, **{k: v for k, v in own.items() if v != ""}}
        parts = int(p["parts"]) if str(p.get("parts", "")).isdigit() else 1
        return float(p.get("part_seconds") or 60) * parts

    def _presets(self):
        try:
            return self.presets()
        except Exception:
            traceback.print_exc()
            return []

    def _look(self, src):
        p = src["params"] if src["kind"] == "own" else src["settings"]
        if src["kind"] == "preset" and not p.get("visual"):
            p = {**next((x for x in self._presets() if x["id"] == src["preset"]), {}), **p}
        return p.get("visual") or "", p.get("quality") or "1080p"

    def estimate(self, src):
        """-> (Sekunden je Video, Zahl der Videos, auf denen die Schätzung beruht). KI-Clips kommen obendrauf."""
        sec, known = self._estimate(src)
        p = src["params"] if src["kind"] == "own" else src["settings"]
        if clips.choice(p)[0] == "figures":
            return sec, known
        speech, parts = self._speech(src), str(p.get("parts") or "")
        return sec + clips.extra_seconds(p, int(parts) if parts.isdigit() else max(1, round(speech / float(p.get("part_seconds") or 60))), speech), known

    def _estimate(self, src):
        look, writes, speech = self._look(src), src["kind"] == "preset", self._speech(src)
        same = [h for h in self.data["history"] if h["writes"] == writes and (h["visual"] == "film") == (look[0] == "film")]
        for pool in ([h for h in same if (h["visual"], h["quality"]) == look],
                     [h for h in same if h["quality"] == look[1]], same):
            if len(pool) >= 2 or (pool and pool is same):
                return speech * statistics.median(h["took"] / h["speech"] for h in pool[-15:]), len(pool[-15:])
        return speech * (FILM_RATIO if look[0] == "film" else RATIO) + (WRITE_SECONDS if writes else 0), 0

    # ------------------------------------------------ Vorhersage
    def forecast(self, until, extra=None):
        """Spielt den Plan durch: key -> {start, end, first (Videos im ersten Fenster), resume, est, known, span, late}"""
        now, out = self.now(), {}
        entries = [e for e in self.data["entries"] if not extra or e["id"] != extra["id"]] + ([extra] if extra else [])
        todo = [o for o in self._due(now) if not extra or o["entry"]["id"] != extra["id"]]
        for e in entries:
            if not e["paused"]:
                low = now + 1 if e is not extra else 0 if e["repeat"] == "once" else now - GRACE
                todo += [o for o in self._occurrences(e, low, until) if self._left(o)]
        spans, t, est = Spans(self.settings["windows"], now, until + 35 * 86400), now, {}
        cur = self.data["current"]
        for o in sorted(todo, key=lambda o: o["at"]):
            eid = o["entry"]["id"]
            if eid not in est:
                est[eid] = self.estimate(o["entry"]["source"])
            sec, known = est[eid]
            left = self._left(o)
            f = {"start": None, "end": None, "first": 0, "resume": None, "est": sec, "known": known, "span": None,
                 "left": left, "behind": t > max(o["at"], now) + 60}
            if cur and cur["key"] == o["key"]:      # das erste läuft schon
                f.update(start=cur["started"], span=spans.next(now), first=1)
                t = f["end"] = max(now, cur["started"] + sec)
                t += BREAK
                left -= 1
            for _ in range(left):
                hit = spans.slot(max(t, o["at"]), sec)
                if not hit:
                    break
                begin, span = hit
                if f["start"] is None:
                    f.update(start=begin, span=span)
                if span == f["span"]:
                    f["first"] += 1
                elif f["resume"] is None:
                    f["resume"] = begin
                f["end"] = begin + sec
                t = f["end"] + BREAK
            out[o["key"]] = f
        return out

    def _warnings(self, o, f, now):
        """Sätze für die Oberfläche, warum ein Termin nicht so läuft wie eingetragen."""
        if not f:
            return []
        out, n = [], f["left"]
        span = f["span"]
        if f["start"] is None:
            return ["Dafür ist in den nächsten Wochen kein Platz in deinen Zeitfenstern."]
        if span and f["est"] > span[1] - span[0]:
            out.append("Ein Video dauert voraussichtlich länger als das Zeitfenster.")
        if f["start"] > max(o["at"], now) + 60:
            why = ("Davor laufen noch andere Videos." if f["behind"] else
                   "Zu dieser Uhrzeit ist kein Zeitfenster offen." if not Spans(self.settings["windows"], o["at"], o["at"]).at(o["at"])
                   else "Das passt nicht mehr ins Zeitfenster.")
            out.append(f"{why} Beginnt voraussichtlich {clock(f['start'], now)}.")
        if f["resume"]:
            out.append(f"Ins Zeitfenster {'passt' if f['first'] == 1 else 'passen'} etwa {f['first']} von {n} Videos. "
                       f"Der Rest folgt {clock(f['resume'], now)}.")
        return out

    # ------------------------------------------------ Ansicht
    def _status(self, o, due, now):
        r, cur = self._run(o["key"]), self.data["current"]
        if cur and cur["key"] == o["key"]:
            return "running"
        if r["state"]:
            return r["state"]                       # missed, skipped, halted
        if not self._left(o):
            return "failed" if r["failed"] else "done" if r["done"] else "cancelled"
        if o["entry"]["paused"]:
            return "paused"
        return "waiting" if o["key"] in due else "planned" if o["at"] > now else "skipped"

    def _view(self, o, f, due, now):
        r, e = self._run(o["key"]), o["entry"]
        return {"key": o["key"], "entry": e["id"], "name": e["name"], "repeat": e["repeat"], "at": iso(o["at"]),
                "count": e["count"], "done": r["done"], "failed": r["failed"], "cancelled": r["cancelled"],
                "error": r["error"], "status": self._status(o, due, now), "start": iso(f and f["start"]),
                "end": iso(f and f["end"]), "minutes": max(1, round(f["est"] * f["left"] / 60)) if f else None,
                "block": max(1, round((f["est"] + BREAK) * f["first"] / 60)) if f else None,       # Länge im ersten Fenster
                "each": max(1, round(f["est"] / 60)) if f else None,
                "known": f["known"] if f else None, "warnings": self._warnings(o, f, now)}

    def view(self, first, days):
        with self.lock:
            now = self.now()
            start = dt.datetime.combine(first, dt.time())
            a, b = ts(start), ts(start + dt.timedelta(days=days))
            due = {o["key"]: o for o in self._due(now)}
            shown = {o["key"]: o for e in self.data["entries"] for o in self._occurrences(e, a, b)}
            cast = self.forecast(min(max(b, now + 8 * 86400), now + 400 * 86400))
            for k, f in cast.items():               # was sich in diese Tage hineinverschiebt
                if k not in shown and f["start"] and f["start"] < b and f["end"] > a:
                    shown[k] = self._find(k)
            missed = [self._find(k) for k, r in self.data["runs"].items() if r["state"] in ("missed", "halted")]
            nxt = min((f["start"] for f in cast.values() if f["start"]), default=None)
            state = dict(self.state)
            if state["kind"] == "idle" and nxt:
                state["text"] = f"Nächstes Video {clock(nxt, now)}."
            return {"now": iso(now), "settings": self.settings, "state": state, "wake_error": self.wake_error,
                    "entries": self.data["entries"],
                    "items": [self._view(o, cast.get(k), due, now) for k, o in sorted(shown.items(), key=lambda x: x[1]["at"])],
                    "missed": [self._view(o, None, due, now) for o in sorted(missed, key=lambda o: o["at"])],
                    "open": [[iso(max(s[0], a)), iso(min(s[1], b))] for s in Spans(self.settings["windows"], a, b).list
                             if s[0] < b and s[1] > a] if self.settings["windows"] else None}

    # ------------------------------------------------ Ändern
    def _look_and_voice(self, d, lang):
        """Einstellungen des Videos prüfen, dieselben Felder wie in „Erstellen“. Leer = Vorschlag des Presets bzw. Standard."""
        out, d = {}, d or {}
        for key, allowed, name in (("visual", styles.STYLES, "Stil"), ("format", jobs.FORMATS, "Format"),
                                   ("quality", jobs.QUALITY, "Auflösung"), ("voice", langs.VOICES, "Stimme")):
            v = d.get(key) or ""
            if v and v not in allowed:
                raise PlanError(f"{name}: Diese Auswahl gibt es nicht mehr.")
            out[key] = v
        parts = str(d.get("parts") or "")
        out["parts"] = parts if parts in ("", "auto") else str(_int(parts, 1, 10, "Parts"))
        out["part_seconds"] = _int(d["part_seconds"], 15, 180, "Sekunden pro Part") if d.get("part_seconds") else ""
        try:
            out["speed"] = round(float(d["speed"]), 2) if d.get("speed") else ""
        except (TypeError, ValueError):
            raise PlanError("Tempo: bitte eine Zahl eingeben.") from None
        if out["speed"] and not 0.6 <= out["speed"] <= 2:
            raise PlanError("Tempo: erlaubt sind 0,6 bis 2.")
        if "captions" in d:
            out["captions"] = bool(d["captions"])
        if d.get("motion"):
            out["motion"], out["clips"] = clips.choice(d)
        if d.get("profile"):
            out["profile"] = str(d["profile"])
        if out["voice"] and lang not in langs.VOICES[out["voice"]]["langs"]:
            raise PlanError("Diese Stimme spricht die gewählte Sprache nicht.")
        if not self.has_voice(lang, out["voice"]):
            raise PlanError(("Diese Stimme ist" if out["voice"] else "Für diese Sprache ist noch keine Stimme")
                            + (" noch nicht" if out["voice"] else "") + " geladen. Das geht unter „Stile & Sounds“.")
        return out

    def _source(self, src):
        kind = (src or {}).get("kind")
        if kind == "own":
            p = {k: v for k, v in (src.get("params") or {}).items()}
            p.update(self._look_and_voice(p, p.get("language") or "en"))
            p.update(parts=p["parts"] or "auto", part_seconds=p["part_seconds"] or 60, captions=p.get("captions", True))
            return {"kind": "own", "params": self.check_own(p)}
        if kind == "library":
            s = {"kind": "library", "language": str(src.get("language") or "de"), "profile": str(src.get("profile") or "")}
            if not self._library(s):
                raise PlanError("Dafür gibt es keine Story in der Sammlung.")
            return {**s, "settings": self._look_and_voice(src.get("settings"), s["language"])}
        if kind == "preset":
            p = next((p for p in self._presets() if p["id"] == src.get("preset")), None)
            if not p:
                raise PlanError("Dieses Preset gibt es nicht mehr.")
            lang = str(src.get("language") or p.get("lang") or "de")
            return {"kind": "preset", "preset": p["id"], "topic": str(src.get("topic") or "").strip()[:300], "language": lang,
                    "settings": self._look_and_voice(src.get("settings"), lang)}
        raise PlanError("Bitte wählen, was gemacht werden soll.")

    def _name(self, src):
        if src["kind"] == "own":
            return src["params"]["story"].strip().split("\n")[0][:120]
        if src["kind"] == "library":
            return "Sammlung" + (f": {src['profile']}" if src["profile"] else "")
        name = next((p["name"] for p in self._presets() if p["id"] == src["preset"]), "Preset")
        return f"{name}: {src['topic']}"[:120] if src["topic"] else name

    def _clean(self, d):
        old = next((e for e in self.data["entries"] if e["id"] == d.get("id")), None)
        now, at = self.now(), _when(d.get("at"))
        repeat = d.get("repeat") or "once"
        if repeat not in ("once", "daily", "weekly"):
            raise PlanError("Unbekannte Wiederholung.")
        e = {"id": old["id"] if old else uuid.uuid4().hex[:8], "at": at.strftime("%Y-%m-%dT%H:%M"), "repeat": repeat,
             "days": _days(d.get("days")) if repeat == "weekly" else [],
             "until": str(_day(d["until"])) if d.get("until") and repeat != "once" else "",
             "count": _int(d.get("count", 1), 1, MAX_COUNT, "Anzahl"), "source": self._source(d.get("source")),
             "paused": bool(d.get("paused")), "moved": {}, "since": now}
        if repeat == "weekly" and not e["days"]:
            raise PlanError("Bitte mindestens einen Wochentag wählen.")
        if e["until"] and e["until"] < e["at"][:10]:
            raise PlanError("Das Enddatum liegt vor dem ersten Termin.")
        if e["source"]["kind"] == "own" and (e["count"] > 1 or repeat != "once"):
            raise PlanError("Ein eigener Text ergibt immer dasselbe Video. Für Serien nimm ein Preset oder die Sammlung.")
        e["name"] = self._name(e["source"])
        if old:
            same = all(old[k] == e[k] for k in ("at", "repeat", "days"))
            if same:
                e.update(moved=old["moved"], since=old["since"])
            if repeat == "once" and same:
                return e                  # nur Anzahl oder Inhalt geändert, die Uhrzeit darf vorbei sein
        if repeat == "once" and ts(at) < now - GRACE:
            raise PlanError("Diese Uhrzeit ist schon vorbei.")
        return e

    def preview(self, d):
        with self.lock:
            e, now = self._clean(d), self.now()
            found = self._occurrences(e, 0 if e["repeat"] == "once" else now - GRACE, 4e9 if e["repeat"] == "once" else now + 370 * 86400)
            if not found:
                raise PlanError("So entsteht kein Termin. Bitte Wochentage und Enddatum prüfen.")
            o = found[0]
            f = self.forecast(o["at"] + 86400, extra=e).get(o["key"])
            return {**self._view(o, f, {}, now), "ends": clock(f["end"], now) if f and f["end"] else ""}

    def save(self, d):
        with self.lock:
            e = self._clean(d)
            if not self._occurrences(e, self.now() - GRACE, self.now() + 370 * 86400) and e["repeat"] != "once":
                raise PlanError("So entsteht kein Termin. Bitte Wochentage und Enddatum prüfen.")
            old = [k for k, x in enumerate(self.data["entries"]) if x["id"] == e["id"]]
            if old:
                self.data["entries"][old[0]] = e
            else:
                self.data["entries"].append(e)
            self._changed()
            return e

    def delete(self, eid):
        with self.lock:
            self._entry(eid)
            self.data["entries"] = [e for e in self.data["entries"] if e["id"] != eid]
            self.data["runs"] = {k: r for k, r in self.data["runs"].items() if not k.startswith(eid + "/")}
            self._changed()

    def pause(self, eid, on):
        with self.lock:
            self._entry(eid)["paused"] = bool(on)
            self._changed()

    def move(self, key, at):
        with self.lock:
            o, when = self._find(key), _when(at)
            if not self._left(o) and self._run(key)["state"] not in ("missed", "skipped", "halted"):
                raise PlanError("Dieser Termin ist schon fertig.")
            if ts(when) < self.now() - GRACE:
                raise PlanError("Diese Uhrzeit ist schon vorbei.")
            text = when.strftime("%Y-%m-%dT%H:%M")
            if o["date"] == "once":
                o["entry"]["at"] = text
            else:
                o["entry"]["moved"][o["date"]] = text
            self._reopen(key)
            self._changed()

    def _reopen(self, key):
        r = self.data["runs"].get(key)
        if r:
            r.update(state="", error="", failed=0, cancelled=0, row=0, restarts=0)

    def skip(self, key):
        with self.lock:
            self._find(key)
            self._run(key, True).update(state="skipped", error="")
            self._changed()

    def resume(self, key):
        """Verpassten, übersprungenen oder angehaltenen Termin (wieder) freigeben."""
        with self.lock:
            o = self._find(key)
            if o["date"] != "once" and o["at"] < self.now() - KEEP_DAYS * 86400:
                raise PlanError("Dieser Termin ist zu lange her. Bitte neu planen.")
            self._run(key, True)                    # hält alte Serientermine sichtbar, siehe _occurrences
            self._reopen(key)
            self._changed()

    def set(self, d):
        with self.lock:
            s = {**self.settings}
            for k in ("paused", "gpu", "game", "wake"):
                if k in d:
                    s[k] = bool(d[k])
            if "max_util" in d:
                s["max_util"] = _int(d["max_util"], 5, 100, "Auslastung")
            if "min_free" in d:
                s["min_free"] = _int(d["min_free"], 0, 64, "Grafikspeicher")
            if "missed" in d:
                if d["missed"] not in ("ask", "run", "skip"):
                    raise PlanError("Unbekannte Auswahl für verpasste Termine.")
                s["missed"] = d["missed"]
            if "windows" in d:
                s["windows"] = [{"days": _days(w.get("days")), "start": f"{_hm(w.get('start')):%H:%M}",
                                 "end": f"{_hm(w.get('end')):%H:%M}"} for w in d["windows"]]
                if any(not w["days"] for w in s["windows"]):
                    raise PlanError("Bitte für jedes Zeitfenster mindestens einen Tag wählen.")
            self.data["settings"] = s
            self._changed()

    # ------------------------------------------------ Ablauf
    def start(self, jobs):
        """Nach dem Programmstart: Was war mit dem Video, das zuletzt lief? Dann im Hintergrund weiterarbeiten."""
        with self.lock:
            old = {e["id"] for e in self.data["entries"] if e["repeat"] == "once" and ts(_when(e["at"])) < self.now() - 90 * 86400
                   and not self._left(self._find(e["id"] + "/once"))}
            self.data["entries"] = [e for e in self.data["entries"] if e["id"] not in old]      # Altes nicht ewig sammeln
            self.data["runs"] = {k: r for k, r in self.data["runs"].items() if k.split("/")[0] not in old}
            cur = self.data["current"]
            if cur:
                j = jobs.get(cur["job"])
                if j and j["status"] == "fertig":
                    self.finished(cur["job"], j)
                else:
                    self._interrupted(cur)
        threading.Thread(target=self._loop, daemon=True, name="planer").start()

    def _interrupted(self, cur):
        """AI Clips wurde mitten im Video beendet: noch einmal versuchen, aber nicht endlos."""
        r = self._run(cur["key"], True)
        r["restarts"] += 1
        if r["restarts"] >= 3:
            r.update(state="halted", error="AI Clips wurde bei diesem Video dreimal beendet.")
        self.data["current"] = None
        self._save()

    def _loop(self):
        while True:
            try:
                wait = self.tick()
            except Exception:
                traceback.print_exc()
                wait = 30
            self.wakeup.wait(wait)
            self.wakeup.clear()

    def _say(self, kind, text):
        self.state = {"kind": kind, "text": text}

    def _alive(self, now):
        last = self.data["alive"]
        if last and now - last > GAP:
            self._after_gap(last, now)
        if not last or now - last >= 60 or now < last:
            self.data["alive"] = now
            self._save()

    def _after_gap(self, last, now):
        """AI Clips war aus oder der PC hat geschlafen. Was hätte in der Zeit laufen sollen?"""
        spans, missed = Spans(self.settings["windows"], last - 8 * 86400, now + 8 * 86400), {}
        cur = self.data["current"]
        for o in self._due(now):
            if cur and cur["key"] == o["key"]:
                continue                                          # rechnet nach dem Aufwachen weiter
            span = spans.next(max(o["at"], last))
            begin = max(o["at"], last, span[0]) if span else now
            if begin >= now - GRACE:
                continue                                          # noch rechtzeitig
            if self.settings["windows"] and (spans.at(now) == span or o["at"] <= last):
                continue                                          # Fenster noch offen, oder der Rest wartet aufs nächste
            missed.setdefault(o["entry"]["id"], []).append(o)
        for found in missed.values():
            for o in found[:-1]:                                  # Serie: nur der letzte verpasste Tag zählt
                self._run(o["key"], True).update(state="skipped", error="Verpasst, der PC war aus.")
            policy = self.settings["missed"]
            if policy != "run":
                self._run(found[-1]["key"], True).update(state="skipped" if policy == "skip" else "missed",
                                                         error="Verpasst, der PC war aus oder im Ruhezustand.")

    def _wake(self, now):
        t = None
        if self.settings["wake"] and not self.settings["paused"]:
            spans, starts = Spans(self.settings["windows"], now, now + 17 * 86400), []
            for e in self.data["entries"]:
                if not e["paused"]:
                    starts += [o["at"] for o in self._occurrences(e, now + 1, now + 8 * 86400) if self._left(o)]
            if self._due(now):                                    # der Rest wartet vielleicht auf das nächste Fenster
                cur = spans.at(now)
                starts.append(cur[1] if cur else now)
            begin = [max(s, w[0]) - 120 for s in starts for w in [spans.next(s)] if w]
            t = min((s for s in begin if s > now + 60), default=None)
        self.wake_error = pcstate.set_wake(t and int(t))

    def tick(self):
        """Ein Schritt. -> Sekunden bis zum nächsten"""
        with self.lock:
            now = self.now()
            self._alive(now)
            self._wake(now)
            if self.data["current"]:
                pcstate.keep_awake()
                self._say("running", "Ein geplantes Video entsteht gerade.")
                return 20
            if self.settings["paused"]:
                self._say("paused", "Der Planer ist pausiert.")
                return 30
            due = self._due(now)
            if not due:
                self.good = 0
                self._say("idle", "")
                return 15
            o = due[0]
            est, _ = self.estimate(o["entry"]["source"])
            reason = self._time_reason(now, est)
            if not reason and self.busy():
                reason = "Erst wird der laufende Auftrag fertig."
            reason = reason or self.blocked()
            if reason:
                self.good = 0
                self._say("waiting", reason)
                return 15
            src, settings = copy.deepcopy(o["entry"]["source"]), dict(self.settings)
        # Ohne Sperre: nvidia-smi kann ein paar Sekunden brauchen
        g = self.gate(settings, self._needs_model(src))
        with self.lock:
            if not g["ok"]:
                self.good = 0
                self._say("waiting", g["text"])
                return 20
            pcstate.keep_awake()
            self.good += 1
            if self.good < 2:                                     # kurze Pause eines anderen Programms reicht nicht
                self._say("waiting", g["text"] + " Gleich geht es los.")
                return 10
            self.good = 0
            now = self.now()
            due = self._due(now)                                  # wurde inzwischen etwas geändert?
            if self.settings["paused"] or not due or due[0]["key"] != o["key"] or self.busy() or self._time_reason(now, est):
                return 1
            self._launch(due[0])
            return 5

    def _time_reason(self, now, est):
        spans = Spans(self.settings["windows"], now, now + 9 * 86400)
        span = spans.at(now)
        if span and fits(now, est, span):
            return ""
        hit = spans.slot(now, est)
        why = "Das nächste Video passt nicht mehr ins Zeitfenster." if span else "Gerade ist kein Zeitfenster offen."
        return why + (f" Weiter geht es {clock(hit[0], now)}." if hit else "")

    def _needs_model(self, src):
        """Schreibt oder plant das Sprachmodell dafür etwas? Fertige Storys aus der Sammlung brauchen es nicht."""
        return src["kind"] == "preset" or src["kind"] == "own" and src["params"].get("story_id") not in self.stories

    def _launch(self, o):
        r = self._run(o["key"], True)
        try:
            params = self._params(o["entry"])
            jid = self.submit({**params, "planned": o["key"]})
        except Exception as e:
            r["failed"] += 1
            r.update(state="halted", error=str(e)[:300])
            self._save()
            return
        r["jobs"] = (r["jobs"] + [jid])[-MAX_COUNT:]
        self.data["current"] = {"key": o["key"], "job": jid, "started": self.now()}
        self._say("running", "Ein geplantes Video entsteht gerade.")
        self._save()

    def _params(self, e):
        """Eintrag -> Felder eines Auftrags, wie bei POST /api/render. Ein Preset schreibt seine Story erst im Auftrag."""
        src = e["source"]
        if src["kind"] == "own":
            return dict(src["params"])
        if src["kind"] == "preset":
            return {"make": {k: src[k] for k in ("preset", "topic", "language", "settings")}, "title": e["name"], "body": "",
                    "profile": "", "part_seconds": 60}
        pool = self._library(src)
        if not pool:
            raise PlanError("Dafür gibt es keine Story in der Sammlung.")
        used = self.data["used"]
        oldest = min(used.get(k, 0) for k, _ in pool)             # erst alle unbenutzten, dann von vorn
        sid, s = random.choice([x for x in pool if used.get(x[0], 0) == oldest])
        used[sid] = self.now()
        look = {"visual": "cartoon", "quality": "1080p", "parts": "auto", "part_seconds": 60, "captions": True,
                **{k: v for k, v in src["settings"].items() if v != "" and k != "profile"}}
        spoken = _spoken(textproc.count_words(s["body"]), {**look, "language": src["language"]})
        if look["parts"] == "auto" and spoken <= look["part_seconds"] * 1.25:      # wegen ein paar Sekunden nicht teilen
            look["parts"] = "1"
        return {"format": "", "voice": None, "speed": None, **look, "story": s["title"] + "\n" + s["body"], "story_id": sid,
                "language": src["language"], "source": None, "profile": s["profile"]}

    def finished(self, jid, job):
        """Jeder Auftrag meldet sich hier, auch von Hand gestartete: daraus kommen die Zeitschätzungen."""
        with self.lock:
            status, p = job.get("status"), job.get("params") or {}
            if status == "fertig":
                words = textproc.count_words(p.get("body") or "")
                if words >= 15 and clips.choice(p)[0] == "figures" and job.get("started") and job.get("finished"):
                    self.data["history"] = (self.data["history"] + [{
                        "visual": p.get("visual") or "cartoon", "quality": p.get("quality") or "1080p", "writes": bool(p.get("make")),
                        "speech": round(_spoken(words, p), 1), "took": round(job["finished"] - job["started"], 1)}])[-80:]
                if p.get("story_id") in self.stories:
                    self.data["used"][p["story_id"]] = self.now()
            cur = self.data["current"]
            if cur and cur["job"] == jid:
                self.data["current"] = None
                if any(cur["key"].startswith(e["id"] + "/") for e in self.data["entries"]):
                    self._count(cur["key"], status, job.get("error") or "")
            self._changed()

    def _count(self, key, status, error):
        r, e = self._run(key, True), self._entry(key.split("/")[0])
        if status == "fertig":
            r.update(done=r["done"] + 1, row=0, restarts=0)
        elif status == "Fehler":
            r.update(failed=r["failed"] + 1, row=r["row"] + 1, error=error)
            if r["row"] >= 2 and self._left({"key": key, "entry": e}):   # nicht die ganze Nacht denselben Fehler
                r["state"] = "halted"
        else:
            r["cancelled"] += 1
