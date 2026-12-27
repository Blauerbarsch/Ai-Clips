"""Szenenplanung mit dem Sprachmodell, gemeinsam für alle Stile.

Erst legt das Modell die Figuren fest, dann plant es die Szenen in kleinen Portionen. So passt auch eine lange
Story in ein lokales Modell. Klappt eine Portion nicht, springt nur dort der einfache Ersatzplan ein.

Ein lokales Modell braucht seine Zeit fast nur fürs Schreiben. Deshalb schreibt es bei den Comic-Stilen pro Satz eine kurze
Zeile (lines) statt JSON mit allen Feldern."""
import json
import os
import re
import time

from . import llm
from .scenes import normalize


def plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log=print, tick=None, progress=None,
         lines=None):
    """simple = kompletter Ersatzplan mit genau einer Szene pro Satz. tick() darf eine Ausnahme werfen und bricht so ab.
    progress(Text, Anteil 0..1) für die Anzeige. lines = (Anleitung, Funktion(Satz, Felder, Figuren) -> Szene) für Kurzzeilen."""
    t0, show = time.time(), progress or (lambda label, part: None)
    try:
        res = _plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log, tick, show, lines)
        log(f"    Szenenplan fertig: {len(res['scenes'])} Szenen in {time.time() - t0:.0f} s")
        return res
    except llm.LLMError as e:   # Modell aus o. ä.: trotzdem ein Video liefern
        log(f"    Kein Szenenplan vom Sprachmodell: {e}")
        log("    Nutze den einfachen Szenenplan.")
        return {**simple, "fallback": True}


def _plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log, tick, show, lines):
    told = []

    def starting():         # kommt während des Starts jede Sekunde
        if not told:
            told.append(log(f"    {llm.START} …"))
        show(llm.start_label(), 0.2 * llm.start_part())
    wait = {"cancelled": tick, "on_start": starting}
    llm.require(starting, tick)
    texts = [title] + sentences
    n = len(texts)
    size = 12 if llm.is_local() else 60
    channel = f"Channel: {prof.get('display_name', '')}\n"
    fields = head_schema["properties"]["cast"]["items"]["properties"]
    keyed = "id" in fields   # Figuren mit id oder mit name

    def check_head(d):
        if not d["cast"] and d.get("kind") == "explainer":      # braucht keine Figuren, eine bleibt als Ersatz ohne Bilder
            d["cast"] = [{"id": "me"}]
        if not d["cast"]:
            raise ValueError("keine Figuren")
        for c in d["cast"]:
            for k, p in fields.items():
                if "enum" in p and c.get(k) not in p["enum"]:
                    c[k] = p["enum"][0]
        if "color" in fields:              # jede Figur bekommt ihre eigene Farbe
            free = [x for x in fields["color"].get("enum", []) if x not in [c["color"] for c in d["cast"]]]
            for i, c in enumerate(d["cast"]):
                if c["color"] in [x["color"] for x in d["cast"][:i]] and free:
                    c["color"] = free.pop(0)
    story = "\n".join(texts)[:24000]
    head = llm.chat_json(system + "\n\nSTEP 1: Define only the head of the plan (the recurring characters, 1 to 5, and the "
                         "other fields of the schema). No scenes yet. Use short lowercase character ids.",
                         f"{channel}\nStory:\n{story}", head_schema, check=check_head, max_tokens=1500, temperature=0.7,
                         on_ready=lambda: show("Szenenplan: Figuren", 0.2), **wait)
    cast = {c["id"]: {k: v for k, v in c.items() if k != "id" and v not in ("none", "None")}
            for c in head["cast"]} if keyed else head["cast"]
    show("Szenenplan: Figuren", 0.25)
    hint = llm.slow_hint()
    if hint:
        log(f"    {hint}")
    if lines:
        return _by_lines(texts, system, channel, head, cast, fix_scene, simple, log, show, wait, *lines)
    out, failed = [], 0
    schema = {"type": "object", "properties": {"scenes": {"type": "array", "items": _limit_ids(scene_schema, cast, keyed)}},
              "required": ["scenes"], "additionalProperties": False}
    for a in range(0, n, size):
        b = min(a + size, n)
        show(f"Szenenplan: Satz {a + 1} von {n}", 0.25 + 0.75 * a / n)
        if n > size:
            log(f"    Szenenplan: Satz {a + 1} bis {b} von {n}")
        lines = "\n".join(f"[{i}] {texts[i]}" for i in range(a, b))
        before = ("Sentences just before (already planned):\n" + "\n".join(texts[max(0, a - 3):a]) + "\n\n") if a else ""
        found = []

        def check(d):
            found[:] = [fix_scene(s, cast) for s in d["scenes"]]
            if not found or not all(isinstance(s.get("first_sentence"), int) and isinstance(s.get("last_sentence"), int)
                                    for s in found):
                raise ValueError("keine Szenen")
        try:
            llm.chat_json(system + "\n\nSTEP 2: The characters are fixed. Plan the scenes for the given sentences only.",
                          f"{channel}Characters: {json.dumps(head['cast'], ensure_ascii=False)}\n\n{before}"
                          f"Plan scenes for sentences {a} to {b - 1}:\n{lines}", schema, check=check,
                          max_tokens=(b - a) * 450 + 500, temperature=0.7, **wait)
            part = _shift(normalize({"scenes": _shift(found, -a)}, b - a)["scenes"], a)
        except llm.LLMError as e:
            log(f"    Satz {a + 1} bis {b}: einfacher Plan ({e})")
            failed += 1
            part = [fix_scene(_recast(s, cast, simple) if keyed else dict(s), cast) for s in simple["scenes"][a:b]]
        out += part
    res = {**head, "cast": cast, "scenes": out}
    if failed:
        res["fallback"] = True   # beim nächsten Mal neu versuchen
    return res


def _by_lines(texts, system, channel, head, cast, fix_scene, simple, log, show, wait, guide, to_scene, least=2):
    """Szenen als Kurzzeilen „Satznummer | …“, least = so viele Trennstriche hat eine Zeile mindestens danach. Fehlende Zeilen werden einmal nachgefragt, dann springt der Ersatzplan ein."""
    n, size, done = len(texts), 20 if llm.is_local() else 60, {}
    system += f"\n\n{guide}\n\n{channel}Characters: {json.dumps(head['cast'], ensure_ascii=False)}"

    def read(text, wanted):
        """Liest fertige Zeilen. Das Modell zählt ab 1, mit 0 für den Titel verrutschten ihm die Zeilen."""
        for line in text.splitlines():
            m = re.match(r"\W*(\d+)\W*\|(.+)", line)
            if m and int(m[1]) - 1 in wanted and m[2].count("|") >= least:
                done[int(m[1]) - 1] = m[2]

    def ask(wanted):
        def live(text):
            read(text.rpartition("\n")[0], wanted)
            show(f"Szenenplan: Satz {min(n, len(done) + 1)} von {n}", 0.25 + 0.75 * len(done) / n)
        first = wanted[0]
        before = "\n".join(f"[{i + 1}] {texts[i]}" + (f"\n{i + 1} |{done[i]}" if i in done else "") for i in range(max(0, first - 2), first))
        read(llm.chat(system, (f"Just before (already planned):\n{before}\n\n" if before else "")
                      + "Write the lines for these sentences:\n" + "\n".join(f"[{i + 1}] {texts[i]}" for i in wanted),
                      max_tokens=len(wanted) * 90 + 200, temperature=0.7, on_text=live, **wait), wanted)

    try:
        for todo in [list(range(a, min(a + size, n))) for a in range(0, n, size)]:
            ask(todo)
            missing = [i for i in todo if i not in done]
            if missing:
                ask(missing)
    except llm.LLMError as e:           # was schon geplant ist, bleibt
        log(f"    Das Sprachmodell ist ausgefallen: {e}")
    scenes, failed = [], [i for i in range(n) if i not in done]
    for i in range(n):
        s = simple["scenes"][i]
        scenes.append(fix_scene(to_scene(i, done[i].split("|"), cast) if i in done else _recast(s, cast, simple), cast))
    if failed:
        log(f"    Einfacher Plan für {len(failed)} von {n} Sätzen")
    res = {**head, "cast": cast, "scenes": scenes}
    if len(failed) > n * 0.1:
        res["fallback"] = True           # beim nächsten Mal neu versuchen
    return res


def _shift(scenes, by):
    return [{**s, "first_sentence": s["first_sentence"] + by, "last_sentence": s["last_sentence"] + by} for s in scenes]


def _limit_ids(schema, cast, keyed):
    """Im Schema nur die festgelegten Figuren erlauben."""
    if not keyed:
        return schema
    s = json.loads(json.dumps(schema))
    s["properties"]["actors"]["items"]["properties"]["id"] = {"type": "string", "enum": list(cast)}
    return s


def _recast(scene, cast, simple):
    """Ersatzszene auf die vom Modell festgelegten Figuren umschreiben."""
    ids = list(cast)
    names = {old: ids[min(i, len(ids) - 1)] for i, old in enumerate(simple["cast"])}
    s = json.loads(json.dumps(scene))
    for a in s.get("actors", []):
        a["id"] = names.get(a["id"], ids[0])
    for k in ("bubble_actor", "particles_actor", "focus"):
        if s.get(k):
            s[k] = names.get(s[k], ids[0])
    return s


def save(plan, path):
    """Plan merken. Ersatzpläne nicht, damit später das Sprachmodell zum Zug kommt."""
    if plan.get("fallback"):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1)
