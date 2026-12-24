"""Web-Schnittstelle für Sprachmodell und Textbearbeitung. webui.py reicht nur Pfad und Daten durch.

POST /api/llm              {} = Status, {"set": {...}} = Einstellungen speichern, {"unload": true} = Modell entladen
POST /api/text/start       {"op": "write"|"retell"|"rephrase"|"shorten"|"lengthen"|"translate"|"custom"|"split",
                            "title", "body", "source", "language", ...}  ->  {"id"}
                           {"op": "preset", "preset": id, "topic", "language"} schreibt eine Story nach Preset, result = Felder für /api/render
POST /api/text/status      {"id"}  ->  {"status": "läuft"|"fertig"|"Fehler"|"abgebrochen", "label", "done", "total",
                                        "text" (Zwischenstand), "result", "error"}
POST /api/text/cancel      {"id"}
"""
import os
import threading
import traceback
import uuid

from . import llm, presets, storygen, textedit

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TASKS, _LOCK = {}, threading.Lock()


class Task:
    def __init__(self):
        self.id = uuid.uuid4().hex[:8]
        self.status, self.label, self.done, self.total = "läuft", "Starte das Modell", 0, 0
        self.text, self.result, self.error, self.stop = "", None, "", False

    # Methoden, die storygen/textedit aufrufen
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

    def view(self):
        return {k: getattr(self, k) for k in ("id", "status", "label", "done", "total", "text", "result", "error")}


def _parts(d):
    return int(d["parts"]) if str(d.get("parts") or "").isdigit() else 0


def _run(task, d, cfg):
    op = d.get("op")
    if op == "preset":
        return presets.job(BASE, cfg, d.get("preset"), language=d.get("language"), topic=d.get("topic") or "",
                           settings=d.get("settings"), task=task)
    common = {"title": d.get("title") or "", "body": d.get("body") or "", "source": d.get("source"),
              "language": d.get("language") or "", "job": task}
    if op == "write":
        if not (d.get("prompt") or "").strip():
            raise llm.LLMError("Bitte beschreibe kurz, worum es gehen soll.")
        llm.require(lambda: task.step(llm.start_label()), task.cancelled)
        # Steht die Länge im Wunsch („3 Parts, ca. 3 Minuten“), gilt sie. Die Oberfläche stellt sich danach darauf ein.
        parts, per, told = storygen.read_wish(d["prompt"], _parts(d), float(d.get("part_seconds") or 60))
        prof = cfg["profiles"].get(d.get("profile")) or {}
        lang = storygen.lang_code(d.get("language"), textedit.detect_language(d["prompt"]))
        title, body = storygen.write_story(d["prompt"], per * parts, parts, lang,
                                           prof.get("display_name", ""), job=task,
                                           speed=float(d.get("speed") or 0) or None, voice=d.get("voice") or "")
        return {"title": title, "body": body, "source": None, "language": lang, "words": textedit.count(body),
                **({"parts": parts, "part_seconds": per} if told else {})}
    if op == "split":
        return textedit.split(parts=_parts(d), part_seconds=float(d.get("part_seconds") or 60), **common)
    return textedit.edit(op, style=d.get("style") or "", wish=d.get("wish") or "",
                         target_words=int(d.get("target_words") or 0), **common)


def _work(task, d, cfg):
    try:
        task.result = _run(task, d, cfg)
        task.status = "fertig"
    except llm.Cancelled:
        task.status = "abgebrochen"
    except Exception as e:
        if not isinstance(e, llm.LLMError):
            traceback.print_exc()
        task.error, task.status = str(e), "Fehler"


def handle(path, data, cfg):
    """-> Antwort als dict oder None, wenn der Pfad nicht hierher gehört."""
    if path == "/api/llm":
        if data.get("set"):
            llm.unload(wait=0)             # altes Modell nicht liegen lassen
            llm.save_settings(data["set"])
        if data.get("unload"):
            llm.unload()
        return llm.status()
    if path == "/api/text/start":
        with _LOCK:
            if any(t.status == "läuft" for t in _TASKS.values()):
                raise llm.LLMError("Es wird gerade noch ein Text bearbeitet. Bitte kurz warten oder abbrechen.")
            task = Task()
            for old in list(_TASKS)[:-20]:
                del _TASKS[old]
            _TASKS[task.id] = task
        threading.Thread(target=_work, args=(task, data, cfg), daemon=True).start()
        return {"id": task.id}
    if path in ("/api/text/status", "/api/text/cancel"):
        task = _TASKS.get(data.get("id"))
        if not task:
            raise llm.LLMError("Dieser Auftrag ist nicht mehr da. Bitte neu starten.")
        if path.endswith("cancel"):
            task.stop = True
        return task.view()
    return None
