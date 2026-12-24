"""Wo endet ein Part? An der spannendsten Stelle in der Nähe der gleichmäßigen Teilung.

choose() fragt das Sprachmodell (eine sehr kurze Antwort je Schnitt), split() teilt danach die gesprochenen Sätze.
Ohne Antwort vom Modell entscheiden einfache Zeichen: eine Frage, „…“ oder ein „Plötzlich“ gleich danach."""
import re

from . import llm

TURN = re.compile(r"\W*(?:plötzlich|doch|aber|dann|bis|da\b|but|then|suddenly|until|and then|und dann)", re.I)
REACH = 0.25          # so weit darf ein Schnitt vom Gleichmaß abweichen, gemessen an der Länge eines Parts


def _near(sizes, n, k, first):
    """Sätze, nach denen Part k enden darf: nah am Ziel, und für jeden weiteren Part bleibt mindestens einer."""
    total, goal, acc, pos = sum(sizes), sum(sizes) * k / n, 0, []
    for s in sizes:
        acc += s
        pos.append(acc)
    allowed = range(first, len(sizes) - (n - k))
    near = [i for i in allowed if abs(pos[i] - goal) <= total / n * REACH]
    return near or [min(allowed, key=lambda i: abs(pos[i] - goal))], pos, goal


def tension(sentences, i):
    """Spannung nach Satz i, 0 bis 3."""
    end = sentences[i].rstrip(' "“”»«')
    return 2 * end.endswith(("?", "…", "...", "？")) + bool(i + 1 < len(sentences) and TURN.match(sentences[i + 1]))


def pick(sentences, near, **kw):
    """Fragt das Sprachmodell, nach welchem der Sätze near die Folge enden soll."""
    def check(d):
        if int(d["cut_after"]) not in near:
            raise ValueError("Stelle liegt außerhalb")
    listing = "\n".join(f"[{i}] {sentences[i]}" for i in range(near[0], min(near[-1] + 2, len(sentences))))
    d = llm.chat_json("You cut stories into episodes. Pick the sentence after which viewers most want to know what happens "
                      "next: a question, a danger or a discovery is open, and the answer comes only after the cut. Never cut "
                      "right after a problem is solved.",
                      f"Sentences:\n{listing}\n\nAfter which number should the episode end? Allowed: {near[0]} to {near[-1]}.",
                      {"type": "object", "properties": {"cut_after": {"type": "integer"}}, "required": ["cut_after"],
                       "additionalProperties": False}, check=check, max_tokens=60, temperature=0.3, **kw)
    return int(d["cut_after"])


def choose(sentences, n, log=print, **kw):
    """-> n - 1 Satznummern, nach denen geschnitten wird. Bei einem Fehler des Modells []."""
    sizes, cuts = [len(s) for s in sentences], []
    if n < 2 or n > len(sentences):
        return []
    try:
        for k in range(1, n):
            near, _, _ = _near(sizes, n, k, cuts[-1] + 1 if cuts else 0)
            cuts.append(pick(sentences, near, **kw) if len(near) > 1 else near[0])
            log(f"    Teil {k} endet mit: {sentences[cuts[-1]][-90:]}")
    except llm.LLMError as e:
        log(f"    Cliffhanger nicht vom Sprachmodell gewählt: {e}")
        return []
    return cuts


def split(durs, sentences, n, cuts=(), max_s=0):
    """-> n Listen von Satznummern. cuts gelten, solange sie zu den echten Sprechzeiten passen."""
    first, out = 0, []
    for k in range(1, n):
        near, pos, goal = _near(durs, n, k, first)
        start = pos[first - 1] if first else 0
        # Kein Part länger als erlaubt, auch die folgenden nicht. Geht das nicht auf, zählt nur die Nähe zum Ziel.
        fits = [i for i in near if pos[i] - start <= max_s and pos[-1] - pos[i] <= max_s * (n - k)] if max_s else near
        near = fits or [min(near, key=lambda i: abs(pos[i] - goal))]
        part = pos[-1] / n
        cut = cuts[k - 1] if len(cuts) == n - 1 and cuts[k - 1] in near else \
            max(near, key=lambda i: tension(sentences, i) - 4 * abs(pos[i] - goal) / part)
        out.append(list(range(first, cut + 1)))
        first = cut + 1
    return out + [list(range(first, len(durs)))]
