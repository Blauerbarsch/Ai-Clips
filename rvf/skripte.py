"""Skript-Planer: schreibt auf Knopfdruck viele Storys auf Vorrat. Videos entstehen daraus erst, wenn man es will.

Store(base, cfg, submit, busy) hält alle Texte in stories/skripte.json (bleibt beim Aktualisieren erhalten) und schreibt
offene Texte nacheinander in einem eigenen Thread. Jeder Text entsteht nach einem Preset (rvf/presets.py), die KI dafür wird
pro Bestellung gewählt und nie still gewechselt. Lokal wartet das Schreiben, solange ein Video die Grafikkarte braucht.

Sind die Themen eines Presets aufgebraucht oder gibt es einen eigenen Wunsch, denkt sich die KI neue Themen aus."""
import json
import os
import random
import threading
import time
import traceback
import uuid

from . import lang as langs
from . import llm, presets, storygen, styles, textproc

MAX_COUNT, MAX_OPEN = 50, 200
# Länge: Parts und Sekunden pro Part, "" = Vorschlag des Presets
LENGTHS = {"": None, "1x30": (1, 30), "1x60": (1, 60), "1x90": (1, 90), "2x60": (2, 60), "3x60": (3, 60)}
FRESH = 12          # so viele neue Themen auf einmal
OPEN = ("wartet", "läuft")


class SkriptError(RuntimeError):
    pass


class _Task:
    """Fortschritt, Abbruch und Pause, dieselben Methoden wie storygen.NullJob."""

    def __init__(self, store, local):
        self.store, self.local, self.stop = store, local, False
        self.label, self.done, self.total, self.text = "Starte", 0, 0, ""

    def step(self, label, done=0, total=0):
        if self.stop:
            raise llm.Cancelled("Abgebrochen.")
        self.label = label
        if total:
            self.done, self.total = done, total

    def show(self, text):
        self.text = text

    def cancelled(self):
        return self.stop

    def pause(self):
        """Vor jeder Anfrage ans Modell, ohne Sperren: Videos gehen vor."""
        before = self.label
        while self.local and not self.stop:
            why = self.store.busy()
            if not why:
                break
            self.label = why
            time.sleep(self.store.wait)
        self.label = before
        if self.stop:
            raise llm.Cancelled("Abgebrochen.")


class Store:
    def __init__(self, base, cfg, submit=None, busy=lambda: "", now=time.time, wait=1.0):
        self.base, self.cfg, self.submit, self.busy, self.now, self.wait = base, cfg, submit, busy, now, wait
        self.path = os.path.join(base, "stories", "skripte.json")
        self.lock, self.wake = threading.RLock(), threading.Event()
        self.rev, self.task, self.thread, self.fails = 1, None, None, 0
        self.data = {"items": [], "topics": {}, "used": {}, "halted": "", **self._load()}
        left = [i for i in self.data["items"] if i["status"] in OPEN]
        for i in left:
            i["status"] = "wartet"
        if left and not self.data["halted"]:
            self.data["halted"] = "AI Clips wurde zwischendurch beendet."

    # ------------------------------------------------ Datei
    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):       # beschädigt: nicht überschreiben, sondern beiseitelegen
            try:
                os.replace(self.path, f"{self.path}.defekt-{int(time.time())}")
            except OSError:
                pass
            return {}

    def _save(self):
        self.rev += 1
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def _item(self, sid):
        for i in self.data["items"]:
            if i["id"] == sid:
                return i
        raise SkriptError("Diesen Text gibt es nicht mehr.")

    # ------------------------------------------------ Ansicht
    def view(self, rev=None):
        with self.lock:
            items = self.data["items"]
            run = next((i for i in items if i["status"] == "läuft"), None)
            out = {"rev": self.rev, "halted": self.data["halted"], "waiting": sum(i["status"] == "wartet" for i in items),
                   "running": None, "average": self._average()}
            if run and self.task:
                t = self.task
                out["running"] = {"name": run["name"], "topic": run["topic"], "provider": run["provider"], "label": t.label,
                                  "done": t.done, "total": t.total, "text": t.text[-600:]}
            if rev != self.rev:
                out["items"] = [{**i, "words": textproc.count_words(i["body"]), "seconds": self._seconds(i)}
                                for i in items if i["status"] not in OPEN]
            return out

    @staticmethod
    def _seconds(i):
        p = i["params"] or {}
        return round(storygen.spoken_seconds(i["body"], i["language"], float(p.get("speed") or 0) or None, p.get("voice") or ""))

    def _average(self):
        """Gemessene Dauer und Kosten je Text, getrennt nach KI. Daraus macht die Oberfläche ihre Schätzung."""
        out = {}
        for provider in ("local", "claude"):
            last = [i for i in self.data["items"] if i["provider"] == provider and i.get("took")][-20:]
            paid = [i["cost"] for i in last if i.get("cost")]
            out[provider] = {"took": sum(i["took"] for i in last) / len(last) if last else None,
                             "cost": sum(paid) / len(paid) if paid else None}
        return out

    def active(self):
        """Wird gerade geschrieben oder geht es gleich weiter?"""
        with self.lock:
            return not self.data["halted"] and any(i["status"] in OPEN for i in self.data["items"])

    # ------------------------------------------------ Bestellen
    def order(self, d):
        try:
            count = int(d.get("count"))
        except (TypeError, ValueError):
            count = 0
        if not 1 <= count <= MAX_COUNT:
            raise SkriptError(f"Bitte eine Anzahl von 1 bis {MAX_COUNT} eintragen.")
        known = {p["id"]: p for p in presets.catalog(self.base) if p["profile"] in self.cfg["profiles"]}
        chosen = [known[i] for i in dict.fromkeys(d.get("presets") or known) if i in known]
        if not chosen:
            raise SkriptError("Bitte mindestens eine Art von Story auswählen.")
        language = d.get("language")
        if language not in langs.LANGS:
            raise SkriptError("Diese Sprache gibt es nicht.")
        if d.get("length", "") not in LENGTHS:
            raise SkriptError("Diese Länge gibt es nicht.")
        provider = d.get("provider") or llm.settings()["provider"]
        self.check(provider)
        size = LENGTHS[d.get("length", "")]
        settings = {"parts": size[0], "part_seconds": size[1]} if size else {}
        wish = " ".join(str(d.get("wish") or "").split())[:300]
        with self.lock:
            if sum(i["status"] in OPEN for i in self.data["items"]) + count > MAX_OPEN:
                raise SkriptError(f"Mehr als {MAX_OPEN} offene Texte gehen nicht auf einmal.")
            turn = []
            for _ in range(count):              # reihum in zufälliger Folge, damit es bunt bleibt
                turn = turn or random.sample(chosen, len(chosen))
                p = turn.pop()
                self.data["items"].append({
                    "id": uuid.uuid4().hex[:10], "status": "wartet", "preset": p["id"], "name": p["name"], "topic": "", "wish": wish,
                    "language": language, "provider": provider, "settings": settings, "title": "", "body": "", "params": None,
                    "error": "", "created": self.now(), "written": None, "took": None, "cost": None, "videos": 0})
            self.data["halted"], self.fails = "", 0
            self._save()
        self._go()

    @staticmethod
    def check(provider):
        """Kann diese KI gerade schreiben? Sonst ein Satz, der sagt, was fehlt."""
        if provider not in ("local", "claude"):
            raise SkriptError("Diese KI gibt es nicht.")
        with llm.use(provider):
            st = llm.status()
        if st["state"] not in ("ready", "standby"):
            raise SkriptError(st["message"])

    # ------------------------------------------------ Schreiben
    def _go(self):
        with self.lock:
            if not self.thread or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._loop, daemon=True)
                self.thread.start()
        self.wake.set()

    def _loop(self):
        while True:
            self.wake.clear()
            with self.lock:
                item = None if self.data["halted"] else next((i for i in self.data["items"] if i["status"] == "wartet"), None)
                if item:
                    item["status"], self.task = "läuft", _Task(self, item["provider"] == "local")
                    task, order = self.task, dict(item)
            if item:
                try:
                    self._write(order, task)
                except Exception:       # zum Beispiel Platte voll: anhalten statt endlos versuchen
                    traceback.print_exc()
                    with self.lock:
                        self.task, self.data["halted"] = None, "Der Text ließ sich nicht speichern."
                        for i in self.data["items"]:
                            i["status"] = "wartet" if i["status"] == "läuft" else i["status"]
                        self.rev += 1
            else:
                self.wake.wait()

    def _write(self, order, task):
        start, new, halt = self.now(), {}, ""
        with llm.use(order["provider"]) as spent:
            try:
                task.pause()
                topic = order["topic"] or self._topic(order, task)
                with self.lock:
                    for i in self.data["items"]:
                        if i["id"] == order["id"]:
                            i["topic"] = topic
                made = presets.job(self.base, self.cfg, order["preset"], language=order["language"], topic=topic,
                                   settings=order["settings"], log=lambda m: None, task=task)
                title, body = storygen.parse_own_text(made.pop("story"))
                new = {"status": "fertig", "title": title, "body": body, "params": made, "error": "", "written": self.now(),
                       "length": textproc.count_words(body), "took": round(self.now() - start, 1)}
            except llm.Cancelled:
                new = {"status": "wartet"}
            except llm.Unavailable as e:         # träfe jeden weiteren Text genauso
                new, halt = {"status": "wartet"}, str(e)
            except Exception as e:
                if not isinstance(e, (llm.LLMError, RuntimeError, ValueError)):
                    traceback.print_exc()
                new = {"status": "Fehler", "error": str(e)[:300]}
        cost = round(llm.cost(spent), 4) or None
        with self.lock:
            self.task = None
            item = next((i for i in self.data["items"] if i["id"] == order["id"]), None)
            if item:                             # sonst inzwischen verworfen
                item.update(new, cost=round((item["cost"] or 0) + cost, 4) if cost else item["cost"])
            self.fails = {"Fehler": self.fails + 1, "fertig": 0}.get(new["status"], self.fails)
            if self.fails >= 3 and any(i["status"] == "wartet" for i in self.data["items"]):
                halt = "Drei Texte hintereinander sind fehlgeschlagen: " + new["error"]
            if halt:
                self.data["halted"] = halt
            self._save()

    def _topic(self, order, task):
        """Ein Thema, zu dem es noch keinen Text gibt: erst die Themen des Presets, dann neue von der KI."""
        p, wish = presets.get(self.base, order["preset"]), order["wish"]
        key = p["id"] + ("|" + wish if wish else "")
        with self.lock:
            used = self.data["used"].get(key, [])
            fresh = [t for t in self.data["topics"].get(key, []) if t not in used]
        pool = fresh or ([] if wish else [t for t in p["topics"] if t not in used])
        if not pool:
            try:
                pool = self._invent(p, wish, used, order["language"], task)
            except (llm.Cancelled, llm.Unavailable):
                raise
            except llm.LLMError:
                pool = []
        topic = random.choice(pool) if pool else wish or presets.pick_topic(self.base, p)
        with self.lock:
            self.data["topics"][key] = [t for t in pool if t != topic] if pool and pool[0] not in p["topics"] else []
            self.data["used"][key] = (used + [topic])[-400:]
            self._save()
        return topic

    @staticmethod
    def _invent(p, wish, used, language, task):
        task.step("Denke mir neue Themen aus")
        schema = {"type": "object", "properties": {"topics": {"type": "array", "items": {"type": "string"}, "minItems": FRESH,
                                                              "maxItems": FRESH}},
                  "required": ["topics"], "additionalProperties": False}
        lines = [f"Kind of story: {p['name']}. {p['text']}"]
        if p["shape"]:
            lines.append(f"Structure of these stories:\n{p['shape']}")
        if p["topics"]:
            lines.append("Topics that worked well, as a model for form and length:\n" + "\n".join(f"- {t}" for t in p["topics"][:8]))
        if used:
            lines.append("Already used, do not repeat them or anything similar:\n" + "\n".join(f"- {t}" for t in used[-60:]))
        if wish:
            lines.append(f"Every topic has to fit this wish of the creator: {wish}")
        lines.append(f"Language: {storygen.LANGUAGES[language]}\nInvent {FRESH} new topics, one short sentence each. Each one is a concrete "
                     "situation with a person who wants something and a problem that is easy to picture. All of them are clearly different "
                     "from each other: other places, other people, other conflicts. Everyday life, no violence, no real persons or brands.")
        data = storygen.ask_json(task, "You collect topics for short story videos that people watch to the end.", "\n\n".join(lines), schema,
                                 max_tokens=1500, temperature=1.0)
        known = {t.lower() for t in used}
        out = [" ".join(t.split())[:300] for t in data["topics"] if isinstance(t, str)]
        return [t for t in dict.fromkeys(out) if t and t.lower() not in known]

    # ------------------------------------------------ Bedienen
    def halt(self):
        """Anhalten: Der angefangene Text beginnt später neu, fertige bleiben."""
        with self.lock:
            if any(i["status"] in OPEN for i in self.data["items"]):
                self.data["halted"] = "Angehalten."
                self._save()
            if self.task:
                self.task.stop = True

    def resume(self):
        with self.lock:
            providers = {i["provider"] for i in self.data["items"] if i["status"] in OPEN}
        for p in providers:
            self.check(p)
        with self.lock:
            self.data["halted"], self.fails = "", 0
            self._save()
        self._go()

    def drop(self):
        """Offene Texte verwerfen, auch den angefangenen."""
        with self.lock:
            if self.task:
                self.task.stop = True
            self.data["items"] = [i for i in self.data["items"] if i["status"] not in OPEN]
            self.data["halted"] = ""
            self._save()

    def retry(self, sid):
        with self.lock:
            i = self._item(sid)
            if i["status"] != "Fehler":
                raise SkriptError("Dieser Text ist schon fertig.")
            i.update(status="wartet", error="", created=self.now())
        self.resume()

    def edit(self, sid, title, body):
        title, body = " ".join(str(title or "").split()), str(body or "").strip()
        if not title or not body:
            raise SkriptError("Titel und Text dürfen nicht leer sein.")
        with self.lock:
            i = self._item(sid)
            if i["status"] != "fertig":
                raise SkriptError("Dieser Text ist noch nicht fertig.")
            i.update(title=title, body=body)
            self._save()

    def delete(self, ids):
        with self.lock:
            self.data["items"] = [i for i in self.data["items"] if i["id"] not in ids or i["status"] in OPEN]
            self._save()

    def params(self, sid, visual=""):
        """Felder für POST /api/render."""
        i = self._item(sid)
        if i["status"] != "fertig":
            raise SkriptError("Dieser Text ist noch nicht fertig.")
        p = {**i["params"], "story": i["title"] + "\n" + i["body"], "story_id": None, "source": {**i["params"]["source"], "script": sid}}
        if visual:
            p["visual"] = styles.or_default(visual)
        if not 0.75 <= textproc.count_words(i["body"]) / max(1, i["length"]) <= 1.25:
            p["parts"] = "auto"                 # von Hand stark geändert: neu aufteilen
        return p

    def videos(self, ids, visual, check):
        """Reiht zu jedem Text ein Video ein. Stimmt bei einem etwas nicht, wird keins eingereiht."""
        with self.lock:
            ready = [check(self.params(sid, visual)) for sid in dict.fromkeys(ids)]
        if not ready:
            raise SkriptError("Bitte erst Texte auswählen.")
        for p in ready:
            self.submit(p)
        return len(ready)

    def used(self, params):
        """Jeder neue Auftrag kommt hier vorbei, auch aus „Erstellen“ und dem Planer: So ist sichtbar, was schon ein Video hat."""
        sid = (params.get("source") or {}).get("script")
        with self.lock:
            for i in self.data["items"]:
                if sid and i["id"] == sid:
                    i["videos"] += 1
                    self._save()

    def handle(self, act, d, check):
        """POST /api/skripte/<act> -> Antwort oder None, wenn es das nicht gibt."""
        ids = [str(i) for i in d.get("ids") or []]
        if act == "start":
            self.order(d)
        elif act == "halt":
            self.halt()
        elif act == "resume":
            self.resume()
        elif act == "drop":
            self.drop()
        elif act == "retry":
            self.retry(d.get("id"))
        elif act == "save":
            self.edit(d.get("id"), d.get("title"), d.get("body"))
        elif act == "delete":
            self.delete(ids)
        elif act == "params":
            with self.lock:
                return self.params(d.get("id"))
        elif act == "videos":
            return {"count": self.videos(ids, d.get("visual") or "", check)}
        else:
            return None
        return {"ok": True}


def engines():
    """Welche KI kann schreiben? Für die Auswahl in der Oberfläche."""
    out = {"chosen": llm.settings()["provider"]}
    for p in ("local", "claude"):
        with llm.use(p):
            st = llm.status()
        out[p] = {"ok": st["state"] in ("ready", "standby"), "message": st["message"], "model": st["claude_model" if p == "claude" else "model"]}
    return out
