"""Text aufbereiten: Markdown/Links raus, Reddit-Abkürzungen ausschreiben,
Schimpfwörter für Instagram entschärfen, in Sätze und Video-Parts aufteilen."""
import re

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

AGE_GENDER = re.compile(r"\(\s*(\d{1,2})\s*([MFmf])\s*\)|\(\s*([MFmf])\s*(\d{1,2})\s*\)")


def _age_gender(m):
    age = m.group(1) or m.group(4)
    g = (m.group(2) or m.group(3)).upper()
    return f", {age}, {'male' if g == 'M' else 'female'},"


def clean(text, soften=True):
    t = text.replace("\r", "")
    # Edits/Updates am Ende, die nur Danksagungen sind, abschneiden
    t = re.split(r"\n\s*(?:\*\*)?(?:EDIT|Edit|ETA)\s*\d*\s*[:\-]", t)[0]
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)          # Markdown-Links
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[*_~#>`^]+", "", t)                         # Markdown-Formatierung
    t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"&[a-z]+;", " ", t)
    t = AGE_GENDER.sub(_age_gender, t)
    for pat, rep in ACRONYMS.items():
        t = re.sub(pat, rep, t)
    if soften:
        for pat, rep in SOFTEN.items():
            t = re.sub(pat, rep, t, flags=re.IGNORECASE)
    t = re.sub(r"\s*,\s*,", ",", t)
    t = re.sub(r",\s*([.!?])", r"\1", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n\n", t)
    t = re.sub(r" +([,.!?;:])", r"\1", t)
    return t.strip()


def sentences(text):
    out = []
    for para in re.split(r"\n+", text):
        para = para.strip()
        if not para:
            continue
        parts = re.split(r"(?<=[.!?…])[\"”’)]?\s+(?=[\"“‘(A-Z0-9])", para)
        for s in parts:
            s = s.strip()
            if not s:
                continue
            # sehr lange Sätze an Kommas/Semikolons teilen (natürlichere TTS-Pausen)
            while len(s.split()) > 40:
                idx = max(s.rfind(", ", 0, len(s) // 2 + 40), s.rfind("; ", 0, len(s) // 2 + 40))
                if idx < 20:
                    break
                out.append(s[: idx + 1])
                s = s[idx + 2:]
            out.append(s)
    return [s for s in out if re.search(r"\w", s)]


def split_parts(sents, words_per_part, max_parts):
    """Teilt Sätze in Parts von ca. words_per_part Wörtern (möglichst gleich groß)."""
    total = sum(len(s.split()) for s in sents)
    n = max(1, round(total / words_per_part + 0.25))
    if n > max_parts:
        return None
    target = total / n
    parts, cur, cnt = [], [], 0
    for s in sents:
        cur.append(s)
        cnt += len(s.split())
        if cnt >= target and len(parts) < n - 1:
            parts.append(cur)
            cur, cnt = [], 0
    if cur:
        parts.append(cur)
    return parts
