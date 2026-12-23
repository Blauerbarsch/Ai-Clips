"""Kinetische Untertitel (ASS): 1–3 Wörter, aktives Wort in Akzentfarbe mit Pop,
Schlüsselwörter größer + in Zweitfarbe mit kleinem Wackler, wörtliche Rede in
Sprechblasen-Boxen. Das ist der Kern des eigenen Looks."""
import re
import unicodedata
from functools import lru_cache

from .textproc import CJK

STRONG = {"never", "always", "suddenly", "police", "dead", "died", "blood", "money", "fired", "screamed",
          "screaming", "lawyer", "cops", "divorce", "pregnant", "cheating", "cheated", "wedding", "everything",
          "nothing", "nobody", "everyone", "refused", "furious", "revenge", "karma", "human", "humans",
          "humanity", "war", "alien", "aliens", "laughed", "silence", "door", "knife", "gun", "dark",
          "midnight", "manager", "boss", "fire", "lied", "lie", "secret", "thousand", "million", "free",
          "nie", "niemals", "immer", "plötzlich", "polizei", "tot", "blut", "geld", "gekündigt", "gefeuert", "schrie",
          "anwalt", "scheidung", "schwanger", "betrogen", "hochzeit", "alles", "nichts", "niemand", "alle", "rache",
          "mensch", "menschen", "menschheit", "krieg", "lachte", "stille", "tür", "messer", "dunkel", "mitternacht",
          "chef", "chefin", "feuer", "gelogen", "lüge", "geheimnis", "tausend", "millionen", "kostenlos"}


def _ass_time(t):
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass_color(hex_color, alpha="00"):
    h = hex_color.lstrip("#")
    return f"&H{alpha}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def is_dialogue(text):
    return bool(re.match(r"^[\"“„»«「『]", text.strip()))


@lru_cache(2)
def _phrases(kana):
    import budoux
    return budoux.load_default_japanese_parser() if kana else budoux.load_default_simplified_chinese_parser()


def tokens(text):
    """Wörter für die Untertitel. Japanisch und Chinesisch werden in kurze Sinnabschnitte geteilt."""
    kana, out = bool(re.search(r"[\u3040-\u30ff]", text)), []
    for w in text.split():
        parts = [w]
        if re.search(f"[{CJK}]", w):
            try:
                parts = _phrases(kana).parse(w)
            except ImportError:      # Paket fehlt noch: feste Stücke
                parts = re.findall(r".{1,5}[、。！？，]*", w)
        for p in parts:
            if out and not re.search(r"[\w„“«\"¿¡「『]", p):   # einzelnes Satzzeichen, z. B. französisch „ !“
                out[-1] += p
            else:
                out.append(p)
    return out


def _syllables(core):
    if re.search(f"[{CJK}]", core):
        return len(core)
    base = "".join(c for c in unicodedata.normalize("NFD", core.lower()) if not unicodedata.combining(c))
    if re.search(r"[a-zа-яαω]", base):
        return len(re.findall(r"[aeiouyаеєиіоуыэюяәөүұαεηιουω]+", base))
    return len(core) / 2.5            # Arabisch, Hindi, Koreanisch …: grob nach Länge


def word_times(timeline):
    """Verteilt Wort-Zeitpunkte innerhalb jedes Satzes nach Silben-ähnlichem Gewicht.
    Rückgabe: [(start, end, wort, ist_dialog)]"""
    words = []
    for start, end, text in timeline:
        toks = tokens(text)
        if not toks:
            continue
        dlg = is_dialogue(text)
        weights = []
        for w in toks:
            core = re.sub(r"[^\w']", "", w)
            wt = max(1.0, _syllables(core)) + 0.15 * len(core)
            if re.search(r"[,;:—،؛、，；：-]$", w):
                wt += 1.2
            if re.fullmatch(r"\d+", core):
                wt += len(core) * 0.8
            weights.append(wt)
        total = sum(weights)
        t = start
        for w, wt in zip(toks, weights):
            d = (end - start) * wt / total
            words.append((t, t + d, w, dlg))
            t += d
    return words


def is_emphasis(word, extra=()):
    core = re.sub(r"[^\w$']", "", word)
    if not core:
        return False
    if len(core) > 1 and core.isupper() and core not in ("I", "OK"):
        return True
    if re.search(r"\d|\$", core) or word.endswith("!"):
        return True
    return core.lower() in STRONG or core.lower() in extra


def group_words(words, max_words=3, max_chars=16):
    groups, cur = [], []
    for w in words:
        if cur and cur[-1][3] != w[3]:       # Wechsel Erzählung <-> Dialog = neue Gruppe
            groups.append(cur)
            cur = []
        cur.append(w)
        text = " ".join(x[2] for x in cur)
        if len(cur) >= max_words or len(text) >= max_chars or re.search(r"[.!?,;:]$", w[2]):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def caption_events(words, theme, accent, accent2, font_size, max_words=3, emphasis_words=(), y=1120, x=540):
    acc, acc2 = ass_color(accent), ass_color(accent2)
    lines = []
    groups = group_words(words, max_words=max_words)
    # "Echo-Wörter": betonte Wörter erscheinen riesig + transparent hinter den Untertiteln
    last_echo = -9.0
    for i, (ws, we, txt, _) in enumerate(words):
        if ws - last_echo < 1.6 or not is_emphasis(txt, emphasis_words):
            continue
        core = re.sub(r"[^\w$']", "", txt).upper()
        if len(core) < 3:
            continue
        last_echo = ws
        fs = min(340, int(1500 / max(4, len(core))))
        rot = -7 if i % 2 else 6
        lines.append(f"Dialogue: 0,{_ass_time(ws)},{_ass_time(ws + 1.6)},Cap,,0,0,0,,"
                     f"{{\\an5\\pos({x},{y - 30})\\frz{rot}\\fs{fs}\\c{acc2}\\3c{acc2}\\bord0\\shad0\\blur2"
                     f"\\alpha&HB4&\\fscx90\\fscy90\\t(0,1600,\\fscx125\\fscy125)\\fad(120,700)}}{core}")
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0][0] if gi + 1 < len(groups) else g[-1][1] + 0.3
        g_end = min(g_end, g[-1][1] + 0.6)
        dlg = g[0][3]
        style = "Bubble" if dlg else "Cap"
        tilt = (-3 if gi % 2 else 3) if dlg else 0
        for wi, (ws, we, _, _) in enumerate(g):
            seg_end = g[wi + 1][0] if wi + 1 < len(g) else g_end
            parts = []
            for wj, (_, _, txt, _) in enumerate(g):
                disp = txt.upper().replace("{", "(").replace("}", ")")
                if dlg:
                    disp = disp.replace('"', "").replace("“", "").replace("”", "").replace("„", "")
                emph = is_emphasis(txt, emphasis_words)
                size = int(font_size * (1.22 if emph else 1.0))
                if wj == wi:
                    col = acc2 if emph else acc
                    wob = "\\t(0,60,\\frz-4)\\t(60,140,\\frz3)\\t(140,200,\\frz0)" if emph else ""
                    parts.append(f"{{\\fs{size}\\c{col}\\fscx112\\fscy112{wob}}}{disp}{{\\r}}")
                elif emph:
                    parts.append(f"{{\\fs{size}\\c{acc2}}}{disp}{{\\r}}")
                else:
                    parts.append(disp)
            pop = "\\fscx60\\fscy60\\t(0,90,\\fscx110\\fscy110)\\t(90,160,\\fscx100\\fscy100)" if wi == 0 else ""
            lines.append(f"Dialogue: 5,{_ass_time(ws)},{_ass_time(seg_end)},{style},,0,0,0,,"
                         f"{{\\an5\\pos({x},{y})\\frz{tilt}{pop}}}{' '.join(parts)}")
    return lines


def ass_header(width, height, font, font_size, accent, box_color):
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,10,5,5,60,60,0,1
Style: Bubble,{font},{int(font_size * 0.92)},&H00FFFFFF,&H00FFFFFF,{ass_color(box_color, '20')},&H64000000,-1,0,0,0,100,100,0,0,3,22,0,5,60,60,0,1
Style: Hud,{font},40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,3,0,5,0,0,0,1
Style: Shape,{font},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
