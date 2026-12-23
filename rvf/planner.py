"""Szenenplanung mit dem Sprachmodell, gemeinsam für alle Stile.

Erst legt das Modell die Figuren fest, dann plant es die Szenen in kleinen Portionen. So passt auch eine lange
Story in ein lokales Modell. Klappt eine Portion nicht, springt nur dort der einfache Ersatzplan ein."""
import json
import os

from . import llm
from .scenes import normalize


def plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log=print, tick=None):
    """simple = kompletter Ersatzplan mit genau einer Szene pro Satz. tick() darf eine Ausnahme werfen und bricht so ab."""
    try:
        return _plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log, tick)
    except llm.LLMError as e:   # Modell aus o. ä.: trotzdem ein Video liefern
        log(f"    Kein Szenenplan vom Sprachmodell: {e}")
        log("    Nutze den einfachen Szenenplan.")
        return {**simple, "fallback": True}


def _plan(title, sentences, prof, system, head_schema, scene_schema, fix_scene, simple, log, tick):
    llm.require(lambda: log("    Sprachmodell startet …"), tick)
    texts = [title] + sentences
    n = len(texts)
    size = 12 if llm.is_local() else 60
    channel = f"Channel: {prof.get('display_name', '')}\n"
    fields = head_schema["properties"]["cast"]["items"]["properties"]
    keyed = "id" in fields   # Figuren mit id oder mit name

    def check_head(d):
        if not d["cast"]:
            raise ValueError("keine Figuren")
        for c in d["cast"]:
            for k, p in fields.items():
                if "enum" in p and c.get(k) not in p["enum"]:
                    c[k] = p["enum"][0]
    story = "\n".join(texts)[:24000]
    head = llm.chat_json(system + "\n\nSTEP 1: Define only the head of the plan (the recurring characters, 1 to 5, and the "
                         "other fields of the schema). No scenes yet. Use short lowercase character ids.",
                         f"{channel}\nStory:\n{story}", head_schema, check=check_head, max_tokens=1500, temperature=0.7, cancelled=tick, on_start=lambda: log("    Sprachmodell startet …"))
    cast = {c["id"]: {k: v for k, v in c.items() if k != "id" and v not in ("none", "None")}
            for c in head["cast"]} if keyed else head["cast"]
    out, failed = [], 0
    schema = {"type": "object", "properties": {"scenes": {"type": "array", "items": _limit_ids(scene_schema, cast, keyed)}},
              "required": ["scenes"], "additionalProperties": False}
    for a in range(0, n, size):
        b = min(a + size, n)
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
                          max_tokens=(b - a) * 450 + 500, temperature=0.7, cancelled=tick, on_start=lambda: log("    Sprachmodell startet …"))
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
