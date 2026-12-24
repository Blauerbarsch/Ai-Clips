"""Vortrag: Wie schnell wird ein Satz gesprochen, und wie lang ist die Pause davor?

Gute Erzähler lesen nicht gleichmäßig vor. Sie ziehen lange Sätze zügig durch, halten vor der Pointe kurz an und sprechen
sie etwas langsamer. Die Regeln schauen nur auf Satzlänge, Absätze, Satzzeichen und Wendewörter, deshalb brauchen sie kein
Sprachmodell und gelten auch für eigene Texte."""
from .cliff import TURN
from .textproc import count_words

SHORT, LONG = 6, 13       # Wörter: so kurz ist eine Pointe, so lang ein Satz mit Anlauf
FLOW, CALM = 0.24, 0.34   # Pause im Absatz, und wenn der Text keine brauchbaren Absätze hat (s)
TURNING = 0.5             # Pause vor „Doch“, „Plötzlich“ und nach einer Frage
PARAGRAPH = 0.6           # Pause vor einem neuen Absatz
POINT = 0.7               # Pause vor einer Pointe
LAST = 0.85               # Pause vor dem letzten Satz


def score(sentences, breaks=()):
    """breaks: Nummern der Sätze, mit denen ein Absatz beginnt. -> [(Tempo, Pause danach), ...]. Tempo 1.0 = wie eingestellt."""
    sizes, end = [count_words(s) for s in sentences], len(sentences) - 1
    if not 1 < len(breaks) <= 0.7 * len(sentences):       # ein einziger Block, oder jede Zeile ein Absatz
        breaks = ()
    tempo, before = [], []
    for i, (s, n) in enumerate(zip(sentences, sizes)):
        t, p = (1.06 if n >= LONG else 1.0), (FLOW if breaks else CALM)
        if i and (sentences[i - 1].rstrip(' "“”»«').endswith(("?", "…", "...", "？")) or TURN.match(s)):
            p = TURNING
        if i in breaks:
            p = PARAGRAPH
        if i and n <= SHORT and sizes[i - 1] >= 2 * n:     # kurzer Satz nach einem deutlich längeren: die Pointe
            t, p = 0.94, POINT
        if i and i == end:
            t, p = 0.93, LAST
        tempo.append(t)
        before.append(p)
    return list(zip(tempo, before[1:] + [CALM]))
