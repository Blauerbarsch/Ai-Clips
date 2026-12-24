"""Schreibweisen, mit denen Supertonic ein Wort richtig ausspricht. Das Modell liest Buchstaben und keine Lautschrift,
bei kurzen, seltenen und fremden Wörtern rät es deshalb manchmal falsch („Heu“ klingt wie „hoh“, „See“ wie „sie“).

Nur die Stimme bekommt diese Schreibweise, Untertitel und Beschreibung nicht. Andere Stimmen (Piper, Qwen) bekommen den
normalen Text, bei Piper macht die geänderte Schreibweise die Aussprache schlechter.
Neue Wörter vorher anhören oder mit einer Spracherkennung prüfen, mit mehreren Stimmen: Was richtig aussieht, klingt oft
nicht besser (aus „Knecht“ wird mit „Knächt“ ein „Knicht“)."""
import re

# Muster für das ganze Wort -> Ersatz. Groß- und Kleinschreibung am Wortanfang bleibt wie im Text.
DE = {
    r"heu": "hoi",
    r"heuballen": "hoiballen",
    r"scheu": "schoi",
    r"spreu": "schproi",
    r"instabil(\w*)": r"instaabil\1",
    r"axt": "akst",
    r"see": "seh",
    r"seemann(s?)": r"sehmann\1",
    r"chefin(nen)?": r"scheffin\1",
    r"croissant(s?)": r"kroassan\1",
}
RULES = {"de": [(re.compile(rf"\b{k}\b", re.I), v) for k, v in DE.items()]}


def respell(text, lang):
    def swap(m, new):
        new = m.expand(new)
        return new[0].upper() + new[1:] if m.group()[0].isupper() else new
    for pat, new in RULES.get(lang, ()):
        text = pat.sub(lambda m: swap(m, new), text)
    return text
