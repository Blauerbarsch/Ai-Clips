"""Chinesischer Text -> Lautschrift-Nummern für die Piper-Stimme „chaowen“ (Pinyin).

Piper nimmt dafür sonst ein eigenes KI-Modell mit weiteren Paketen. Hier übernimmt pypinyin (MIT, klein) diese
Aufgabe. Zeichen mit mehreren Aussprachen erkennt es über sein Wörterbuch, also nicht immer."""
import re

DIGITS = "零一二三四五六七八九"
INITIALS = ("zh", "ch", "sh", *"bpmfdtnlgkhjqxrzcsyw")   # lange zuerst
PAUSES = "。.？?！!—…、，,：:；; "


def number(n, top=True):
    """Ganze Zahl in chinesischen Zeichen: 12 -> 十二, 105 -> 一百零五, 110 -> 一百一十."""
    if n < 10:
        return DIGITS[n]
    for size, unit in ((10 ** 8, "亿"), (10 ** 4, "万"), (1000, "千"), (100, "百"), (10, "十")):
        if n >= size:
            head, rest = divmod(n, size)
            out = ("" if top and size == 10 and head == 1 else number(head)) + unit
            return out + ("零" if 0 < rest < size // 10 else "") + (number(rest, False) if rest else "")


def _spoken(m):
    whole, _, frac = m.group().partition(".")
    if len(whole) > 12 or (len(whole) > 1 and whole[0] == "0"):
        out = "".join(DIGITS[int(c)] for c in whole)
    else:
        out = number(int(whole))
    return out + ("点" + "".join(DIGITS[int(c)] for c in frac) if frac else "")


def spell_numbers(text):
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(r"([12]\d{3})(?=年)", lambda m: "".join(DIGITS[int(c)] for c in m.group()), text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*[%％]", r"百分之\1", text)
    return re.sub(r"\d+(?:\.\d+)?", _spoken, text)


def phonemes(text):
    from pypinyin import Style, lazy_pinyin
    out = []
    for syl in lazy_pinyin(spell_numbers(text), style=Style.TONE3, neutral_tone_with_five=True, v_to_u=False,
                           errors=lambda s: list(s)):
        m = re.fullmatch(r"([a-zü]+)([1-5])", syl)
        if not m:
            if syl in PAUSES and (not out or out[-1] not in PAUSES):
                out.append(syl)
            continue
        base = m.group(1).replace("ü", "v")
        ini = next((i for i in INITIALS if base.startswith(i)), "")
        out += [ini or "Ø", base[len(ini):], m.group(2)]
    return out


def phoneme_ids(text, id_map):
    ids = list(id_map["^"])
    for p in phonemes(text):
        if p in id_map:
            ids += id_map[p]
            if p in "12345" or p in PAUSES:   # Trenner nach jeder Silbe, nicht nach jedem Laut
                ids += id_map["_"]
    return ids + list(id_map["$"])
