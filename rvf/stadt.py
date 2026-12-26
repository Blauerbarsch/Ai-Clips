"""Riesen über der Stadt: Kommt in der Story ein Riesentier vor, steht es im Stil „In dieser Stadt“ hinter den Häusern.

Das Sprachmodell muss dafür nichts tun, der Text entscheidet. Andere Stile übergehen das Feld „giant“."""
import re

KINDS = {"ente": r"(?:ente|enten|duck)\b", "katze": r"(?:katzen?|kater|cat|kitten)\b", "baby": r"(?:baby|babys)\b",
         "hamster": r"hamsters?\b"}
BIG = r"(?:riesen|\briesig\w*|\bgigantisch\w*|\bhaushoh\w*|\bgiant|\bhuge|\benormous|\bgigantic)"
SLEEP = r"\b(?:schl[aä]f\w*|schlief\w*|eingeschlafen|schnarch\w*|asleep|sleep\w*|slept|snor\w+)\b"
# „Weck sie nicht“ und „damit sie nicht aufwacht“ sind Regeln, sie wecken niemanden
AWAKE = (r"\b(?:wacht[e]?\b[^.!?]{0,25}\bauf|(?:ist|war|wurde|sofort|plötzlich) (?:\w+ )?(?:wach|aufgewacht)|öffnet\w* [^.!?]{0,20}augen?|macht\w* [^.!?]{0,20}augen? auf|"
         r"wakes up|woke up|(?:is|was) (?:wide )?awake|opens? [^.!?]{0,20}eyes?|opened [^.!?]{0,20}eyes?)\b")
NOT = r"\b(?:nicht|nie|niemals|not|never|don't|doesn't|won't)\b"
INDOORS = ("kitchen", "office", "meeting", "door", "home", "bridge", "corridor", "engine", "planet", "space", "station")


def find(text):
    """Welcher Riese spielt mit? Es zählt nur ein Tier, vor dem „Riesen“, „riesig“ oder „giant“ steht."""
    for kind, words in KINDS.items():
        if re.search(BIG + r"(?:\W*\w+){0,1}?\W*" + words, text, re.I):
            return kind
    return None


def giants(plan, texts):
    """Trägt in jede Szene unter freiem Himmel den Riesen ein, ab dem Satz, der ihn zuerst nennt: schlafend oder wach."""
    kind = find(" ".join(texts))
    if not kind:
        return plan
    asleep, seen = bool(re.search(SLEEP, " ".join(texts), re.I)), False
    for s in plan["scenes"]:
        said = " ".join(texts[s["first_sentence"]:s["last_sentence"] + 1])
        seen = seen or bool(re.search(KINDS[kind], said, re.I))
        named = re.search(KINDS[kind], said, re.I) or re.search(r"\b(?:sie|er|es|she|he|it)\b", said, re.I)
        if re.search(AWAKE, said, re.I) and not re.search(NOT, said, re.I) and named:
            asleep = False
        elif not asleep and re.search(r"\b(?:eingeschlafen|schläft [^.!?]{0,20}(?:ein|wieder)|schlief [^.!?]{0,20}(?:ein|wieder)|fell asleep|falls asleep|back to sleep|asleep again)\b", said, re.I):
            asleep = True
        if seen and s["setting"] not in INDOORS:
            s["giant"] = f"{kind}_{'schlaf' if asleep else 'wach'}"
    return plan
