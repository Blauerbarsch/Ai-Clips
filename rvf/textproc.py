"""Text aufbereiten: Markdown/Links raus, Reddit-Abkürzungen ausschreiben,
Schimpfwörter für Instagram entschärfen, in Sätze und Video-Parts aufteilen."""
import re

from . import lang as langs

ACRONYMS = {
    r"\bAITAH?\b": "Am I the a-hole",
    r"\bWIBTA\b": "Would I be the a-hole",
    r"\bNTA\b": "not the a-hole",
    r"\bYTA\b": "you're the a-hole",
    r"\bESH\b": "everyone sucks here",
    r"\bTIFU\b": "Today I messed up",
    r"\bTL;?DR:?": "In short:",
    r"\bHFY\b": "H F Y",
    r"\bMIL\b": "mother-in-law",
    r"\bFIL\b": "father-in-law",
    r"\bSIL\b": "sister-in-law",
    r"\bBIL\b": "brother-in-law",
    r"\bSO\b": "partner",
    r"\bBF\b": "boyfriend",
    r"\bGF\b": "girlfriend",
    r"\bDH\b": "my husband",
    r"\bIIRC\b": "if I remember correctly",
    r"\bIMO\b": "in my opinion",
    r"\bTBH\b": "to be honest",
    r"\bIRL\b": "in real life",
    r"\bOP\b": "O P",
    r"\bLOL\b": "",
    r"\blol\b": "",
    r"\bw/o\b": "without",
    r"\bw/": "with ",
    r"\bppl\b": "people",
    r"\bbc\b": "because",
    r"\bidk\b": "I don't know",
    r"\bimo\b": "in my opinion",
    r"\btbh\b": "to be honest",
}

# Instagram drosselt Reels mit harten Schimpfwörtern. Gesprochen + angezeigt wird die Ersatzform.
SOFTEN = {
    r"\bfuck(ing|ed|er|ers|s)?\b": lambda m: {"ing": "freaking", "ed": "messed", "er": "jerk", "ers": "jerks", "s": "freaks"}.get(m.group(1) or "", "freak"),
    r"\bshit(ty)?\b": lambda m: "crappy" if m.group(1) else "crap",
    r"\bbitch(es)?\b": lambda m: "jerks" if m.group(1) else "jerk",
    r"\basshole(s)?\b": lambda m: "a-holes" if m.group(1) else "a-hole",
    r"\bdick(s)?\b": lambda m: "jerks" if m.group(1) else "jerk",
    r"\bkill(ed|ing|s)?\b": lambda m: "unalive" + {"ed": "d", "ing": "ing", "s": "s"}.get(m.group(1) or "", ""),
    r"\bsuicide\b": "self-unaliving",
    r"\bdamn\b": "dang",
}

# Deutsch: Abkürzungen ausschreiben, sonst liest die Stimme Buchstaben vor und der Punkt trennt den Satz.
ACRONYMS_DE = {
    r"\b(?:BIDA|AITAH?)\b": "Bin ich das A-Loch",
    r"\bNDA\b(?=\s*[.,!])": "nicht das A-Loch",
    r"\bTIFU\b,?": "Heute habe ich Mist gebaut:",
    r"\bTL;?DR:?": "Kurz gesagt:",
    r"\bz\. ?B\.": "zum Beispiel",
    r"\bd\. ?h\.": "das heißt",
    r"\bu\. ?a\.": "unter anderem",
    r"\bbzw\.": "beziehungsweise",
    r"\bca\.": "circa",
    r"\bevtl\.": "eventuell",
    r"\bggf\.": "gegebenenfalls",
    r"\bDr\.": "Doktor",
    r"\bNr\.": "Nummer",
    r"\bStr\.": "Straße",
    r"\bmMn\b": "meiner Meinung nach",
    r"\bkA\b": "keine Ahnung",
    r"\b(?:LOL|lol)\b": "",
}
SOFTEN_DE = {
    r"\bscheiße\b": "Mist",
    r"\bbeschissen(e[nrsm]?)?\b": lambda m: "mies" + (m.group(1) or ""),
    r"\bverfickt(e[nrsm]?)?\b": lambda m: "verflixt" + (m.group(1) or ""),
    r"\bfick dich\b": "zieh Leine",
    r"\barschloch\b": "A-Loch",
    r"\barschlöcher\b": "A-Löcher",
    r"\bschlampe\b": "Ziege",
    r"\b(?:hurensohn|wichser)\b": "Mistkerl",
}

AGE_GENDER = re.compile(r"\(\s*(\d{1,2})\s*([MFWmfw])\s*\)|\(\s*([MFWmfw])\s*(\d{1,2})\s*\)")


def _age_gender(m, lang="en"):
    age = m.group(1) or m.group(4)
    g = (m.group(2) or m.group(3)).upper()
    if lang not in ("de", "en"):      # in anderen Sprachen nur das Alter vorlesen
        return f", {age},"
    male, female = ("männlich", "weiblich") if lang == "de" else ("male", "female")
    return f", {age}, {male if g == 'M' else female},"


_EDIT = re.compile(r"\n[ \t]*(?=(?:\*\*)?(?:EDIT|Edit|ETA|UPDATE|Update)\b[^\n:]{0,20}(?::|\s-))")
_THANKS = re.compile(r"\b(?:thanks?|thank you|thx|awards?|gold|upvotes?|blew up|inbox|typos?|spelling|grammar|formatting|on mobile|"
                     r"danke|dankeschön|vielen dank|auszeichnung(?:en)?|tippfehler|rechtschreibung|formatierung)\b", re.I)


def _drop_empty_edits(text):
    """Edits und Updates gehören zur Story und werden vorgelesen. Nur kurze Danksagungen und
    Hinweise auf Tippfehler fallen weg."""
    first, *rest = _EDIT.split("\n" + text)
    keep = []
    for part in rest:
        if len(part.split()) <= 45 and _THANKS.search(part):
            continue
        # „EDIT“ in Großbuchstaben würde die Stimme buchstabieren
        keep.append(re.sub(r"^((?:\*\*)?)(EDIT|UPDATE|ETA)\b", lambda m: m[1] + {"ETA": "Edit"}.get(m[2], m[2].capitalize()), part))
    return "\n".join([first] + keep).strip("\n")


def clean(text, soften=True, lang=None):
    lang = langs.pick(lang, text)
    t = text.replace("\r", "")
    t = _drop_empty_edits(t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)          # Markdown-Links
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[*_~#>`^]+", "", t)                         # Markdown-Formatierung
    t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"&[a-z]+;", " ", t)
    t = AGE_GENDER.sub(lambda m: _age_gender(m, lang), t)
    for pat, rep in {"de": ACRONYMS_DE, "en": ACRONYMS}.get(lang, {}).items():
        t = re.sub(pat, rep, t)
    if soften:
        for pat, rep in {"de": SOFTEN_DE, "en": SOFTEN}.get(lang, {}).items():
            t = re.sub(pat, rep, t, flags=re.IGNORECASE)
    t = re.sub(r"\s*,\s*,", ",", t)
    t = re.sub(r",\s*([.!?])", r"\1", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n\n", t)
    t = re.sub(r" +([,.!?;:])", r"\1", t)
    return t.strip()


# „am 3. Mai“, „im 4. Stock“: Der Punkt gehört zur Zahl und beendet keinen Satz.
ORDINAL_DE = re.compile(r"\b(\d{1,2})\. (?=(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|"
                        r"Dezember|Stock|Etage|Klasse|Platz|Geburtstag|Mal|Tag|Versuch|Woche|Monat)\b)")


CJK = r"\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"   # Schriften ohne Leerzeichen (Japanisch, Chinesisch)
_END = re.compile(r"""[.!?…؟۔।॥]+["“”’»)\]]?[^\S\u00a0]+   # Satzzeichen, dann Leerraum
                      |[。！？]+[」』”’）]*\s*""", re.X)              # ostasiatische Satzzeichen brauchen keinen Leerraum


def split_sentences(para):
    """Teilt einen Absatz in allen Schriften in Sätze. Geht es klein weiter („3. května“), ist der Satz nicht zu Ende."""
    out, a = [], 0
    for m in _END.finditer(para):
        nxt = re.match(r"(?:[–—]\s?)?[\"“‘„«»(¿¡]*(\w)", para[m.end():])
        if m.group()[0] in "。！？" or nxt and not nxt.group(1).islower():
            out.append(para[a:m.end()].strip())
            a = m.end()
    return [s for s in out + [para[a:].strip()] if s]


def count_words(text):
    """Wörter zählen. Japanisch und Chinesisch haben keine Leerzeichen, dort nach Sprechdauer umgerechnet."""
    n = len(re.findall(f"[{CJK}]", text))
    if not n:
        return len(text.split())
    per = 2.6 if re.search(r"[\u3040-\u30ff]", text) else 1.7
    return len([w for w in re.sub(f"[{CJK}]", " ", text).split() if re.search(r"\w", w)]) + max(1, round(n / per))


def pieces(text, size):
    """Schneidet Text ohne Satzzeichen in Stücke von etwa size Wörtern."""
    if re.search(f"[{CJK}]", text):
        step = max(1, len(text) * size // max(1, count_words(text)))
        return [text[i:i + step] for i in range(0, len(text), step)]
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def tail(text, n):
    """Etwa die letzten n Wörter."""
    return text[-2 * n:] if re.search(f"[{CJK}]", text) else " ".join(text.split()[-n:])


def _sentences(text):
    """[(Satz, beginnt hier ein Absatz?), ...]"""
    text = ORDINAL_DE.sub("\\1.\u00a0", text)
    out = []
    for para in re.split(r"\n+", text):
        first = True
        for s in split_sentences(para.strip()):
            s, done = s.replace("\u00a0", " "), []
            # sehr lange Sätze an Kommas/Semikolons teilen (natürlichere TTS-Pausen)
            while count_words(s) > 40:
                cut = max((m.end() for m in re.finditer(r"[,;،؛]\s|[，、；]", s) if m.end() <= len(s) // 2 + 40), default=0)
                if cut < 20:
                    break
                done.append(s[:cut].strip())
                s = s[cut:]
            for x in done + [s]:
                if re.search(r"\w", x):
                    out.append((x, first))
                    first = False
    return out


def sentences(text):
    return [s for s, _ in _sentences(text)]


def paragraph_starts(text):
    """Nummern der Sätze aus sentences(), mit denen ein neuer Absatz beginnt."""
    return {i for i, (_, first) in enumerate(_sentences(text)) if first}


def split_parts(sents, words_per_part, max_parts):
    """Teilt Sätze in Parts von ca. words_per_part Wörtern (möglichst gleich groß)."""
    total = sum(count_words(s) for s in sents)
    n = max(1, round(total / words_per_part + 0.25))
    if n > max_parts:
        return None
    target = total / n
    parts, cur, cnt = [], [], 0
    for s in sents:
        cur.append(s)
        cnt += count_words(s)
        if cnt >= target and len(parts) < n - 1:
            parts.append(cur)
            cur, cnt = [], 0
    if cur:
        parts.append(cur)
    return parts
