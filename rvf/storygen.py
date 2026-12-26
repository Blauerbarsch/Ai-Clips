"""Schreibt aus deinem eigenen Prompt eine fertige Story (Titel + Text) in passender Länge.
Benutzt das eingestellte Sprachmodell (rvf/llm.py), normalerweise lokal. Lange Storys entstehen Abschnitt für Abschnitt,
weil lokale Modelle in einem Rutsch zu kurz schreiben."""
import contextlib
import re

from . import lang as langs
from . import llm, ton
from .textproc import count_words, tail

WORDS_PER_SECOND = 2.7   # Kokoro (Englisch) mit dem Tempo der Profile
# Gemessen mit Satzpausen bei Tempo 1.0. Zeichen pro Sekunde schwanken je Text nur um 2 bis 3 %, Wörter um 6 %.
RATES = {"piper": {"words": 3.4, "chars": 19.5}, "": {"words": 2.7, "chars": 15.5}}
SPEED = 1.05             # Tempo der meisten Profile
LANGUAGES = langs.LLM_NAMES

def style_for(kind, wish="", language="en"):
    return ton.whatif(language) if kind == "whatif" else ton.stadt(language) if kind == "stadt" else ton.reddit(wish, language)


# Erst die Ideen, dann der Text: Ohne diesen Schritt erzählt ein kleines Modell nur brav nach, was im Wunsch steht.
IDEAS = {"opening_line": "the first sentence of the story, already in the middle of the trouble",
         "conflict": "what the narrator (I) wants, who or what stands in the way, and why that makes perfect sense to the other side",
         "ending": "how it ends: a surprise that follows from what the people wanted and needs no explanation",
         "last_line": "the last sentence, short, something from the beginning comes back in it"}
OUTLINE = {"type": "object", "properties": {
    "title": {"type": "string"}, "people_and_places": {"type": "string"}, **{k: {"type": "string"} for k in IDEAS},
    "beats": {"type": "array", "items": {"type": "string"}}},
    "required": ["title", "people_and_places", *IDEAS, "beats"], "additionalProperties": False}
# „Was wäre, wenn“ hat keinen Gegner, sondern eine Aufgabe, an der alles schiefgeht.
TASK = "what the viewer (you) has to do there, and which ordinary thing is missing for it"


def idea_guide(kind="reddit"):
    return " ".join(f"{k}: {TASK if kind == 'whatif' and k == 'conflict' else v}." for k, v in IDEAS.items())


# Womit ein Entwurf besser wird, für ganze Storys und einzelne Abschnitte
CHECKS = ("Read it like a viewer who hears it only once, then write the final version:\n"
          "1. Where the viewer would ask 'why?' or 'who?', give the reason in a few words. Cut whatever does not belong to the "
          "conflict.\n"
          "2. Replace reported speech and general statements ('he complained', 'it does not work well') with what exactly was said, "
          "done or seen.\n"
          "3. Turn the flattest sentences into the best lines of the story, in the tone of the example.\n"
          "4. Rhythm like the example: two or three flowing sentences linked by 'but', 'so' or 'because', then one very short one. Never "
          "three short sentences in a row, never two in a row that begin with the same word. A new paragraph before every turn.\n")
CLIFF = ("What happens at the cliffhanger is real and has consequences. It is never a false alarm ('it was only ...'), "
         "and the answer makes things worse or turns them upside down. Finish the sentence before you stop.")


def _engine(voice):
    return ((langs.VOICES.get(voice or "") or {}).get("spec") or {}).get("engine", "")


def words_per_second(language, speed=None, voice=""):
    """Wie viele Wörter pro Sekunde die Stimme schafft. Dieselbe Rechnung steht als wps() in webui.html."""
    engine = _engine(voice)
    if lang_code(language) == "de" or engine in ("supertonic", "qwen"):
        return RATES.get(engine, RATES[""])["words"] * (speed or SPEED)
    return WORDS_PER_SECOND             # das Tempo der englischen Profile gleicht nur langsame Stimmen aus


def spoken_seconds(text, language, speed=None, voice=""):
    """Geschätzte Sprechdauer. Bei Deutsch und Englisch nach Zeichen, das ist genauer als nach Wörtern."""
    engine, code = _engine(voice), lang_code(language)
    if code == "de" or code == "en" and engine in ("supertonic", "qwen"):
        return len(" ".join(text.split())) / RATES.get(engine, RATES[""])["chars"] / (speed or SPEED)
    return count_words(text) / words_per_second(language, speed, voice)


def _overhead(title, parts, seconds):
    """Sekunden, die nicht zur Story gehören: Titel mit Pause in jedem Part, „Teil 2“ und „Folgt für Teil 2“."""
    return parts * (seconds(title) + 0.7) + (parts - 1) * 3.6


class NullJob:
    """Fortschritt/Abbruch. Die Oberfläche übergibt ihren eigenen Auftrag mit denselben Methoden."""
    def step(self, label, done=0, total=0): pass
    def show(self, text): pass
    def cancelled(self): return False


def lang_code(language, default="en"):
    """Kürzel aus „de“, „German“, „Deutsch“ oder „de-DE“; unbekannt oder leer: default."""
    l = str(language or "").strip().lower()
    for names in (LANGUAGES, langs.LANGS, langs.NATIVE):
        for code, name in names.items():
            if l and l == name.lower():
                return code
    code = re.split(r"[-_]", l)[0]
    return code if code in LANGUAGES else default


def hooks(job):
    """Rückfragen des Sprachmodells an den Auftrag: abgebrochen? wartet? startet? bereit?"""
    if hasattr(job, "pause"):       # hier hält noch niemand eine Sperre, also darf gewartet werden
        job.pause()
    before = getattr(job, "label", "")
    return {"cancelled": job.cancelled, "on_start": lambda: job.step(llm.start_label()),
            "on_ready": lambda: job.step(before if before and not before.startswith(llm.START) else "Schreibe"),
            "on_wait": lambda: job.step("Warte, bis das Video fertig gerendert ist")}


def ask(job, system, user, words, prefix="", temperature=0.8):
    """Fließtext vom Modell, mit Live-Anzeige. words = erwartete Länge (begrenzt Endlosschleifen)."""
    return tidy(llm.chat(system, user, max_tokens=int(words * 6 + 400), temperature=temperature,
                         on_text=lambda t: job.show(prefix + t), **hooks(job)))


def ask_json(job, system, user, schema, check=None, max_tokens=4000, temperature=0.7):
    return llm.chat_json(system, user, schema, check=check, max_tokens=max_tokens, temperature=temperature,
                         **hooks(job))


def tidy(t):
    """Entfernt, was Modelle gern drumherum schreiben (Codeblöcke, Vorreden, Markdown)."""
    t = re.sub(r"^```\w*\n|\n```$", "", t.strip())
    t = re.sub(r"\A(?:here(?:'s| is| are)|hier (?:ist|sind|kommt)|sure|gerne|natürlich|okay|ok)\b[^\n]{0,120}:\s*\n+", "", t,
               flags=re.I)
    t = re.sub(r"\*\*|__|^#+\s*|^\s*---+\s*$", "", t, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def split_title(text):
    """Antwort im Format „Titel, Leerzeile, Story“."""
    first, _, rest = tidy(text).partition("\n")
    if not rest.strip():
        raise llm.BadAnswer("Das Modell hat keine vollständige Story geliefert. Bitte noch einmal versuchen.")
    return re.sub(r"^(title|titel)\s*:\s*", "", first.strip(), flags=re.I).strip('"„“” '), rest.strip()


def write_long(job, outline, words, language, extra="", epilogue=False, style="", parts=1):
    """Schreibt eine Story Abschnitt für Abschnitt nach einem Ablaufplan. epilogue: danach EDIT und UPDATE anhängen.
    parts: so viele Folgen hat das Video. Jede außer der letzten endet mit dem Ende eines Abschnitts und einem Cliffhanger."""
    beats, body = outline["beats"], ""
    parts = parts if len(beats) % parts == 0 else 1       # Ablauf und Folgen passen nicht zusammen
    after = min(0.28, 0.6 / parts) if epilogue else 0     # Anteil von EDIT und UPDATE, beides liegt im letzten Part
    main, each = round(words * (1 - after)), len(beats) / parts
    goals = [min(main, round(words / parts * (i + 1) / each)) if parts > 1 and i + 1 <= each * (parts - 1) else
             None for i in range(len(beats))]             # Wörter, die nach Abschnitt i dastehen sollen
    total = len(beats) + bool(epilogue)
    plan = "\n".join(f"{i + 1}. {b}" for i, b in enumerate(beats))
    head = (f"Language: {LANGUAGES[language]}\nTitle: {outline['title']}\n"
            f"People and places: {outline['people_and_places']}\n{extra}\n{_plan_text(outline)}\n\nOutline of the whole story:\n{plan}\n\n")
    for i, beat in enumerate(beats):
        job.step(f"Schreibe Abschnitt {i + 1} von {total}", i, total)
        last = i == len(beats) - 1
        have = count_words(body)
        per = max(40, goals[i] - have if goals[i] else round((main - have) / (len(beats) - i)))   # gleicht frühere Längen aus
        end = ("Stop after this section, do not end the story yet." if not last else
               "End the post here, before anything is resolved: the author asks the readers for their judgement. Do not "
               "write any edit or update yet." if epilogue else "Bring the story to its end. The last line is a punchline or an "
               "image that picks up a detail from the beginning, never a moral, a lesson or a general question.")
        part_end = parts > 1 and not last and (i + 1) % each == 0
        if part_end:
            end = (f"This section is the end of episode {round((i + 1) / each)}. End it on a cliffhanger: the last sentence opens "
                   "a question, a danger or a discovery, and you stop BEFORE the answer. Do not announce another part. " + CLIFF)
        user = head
        if body:
            user += f"The story so far ends like this:\n...{tail(body, 130)}\n\n"
        user += (f"Now write ONLY section {i + 1} ({beat}), about {per} words. "
                 + ("Start with the hook. " if i == 0 else
                    "Start with the answer to the cliffhanger. " + CLIFF + " Tell only new things, never reuse an earlier sentence. "
                    if parts > 1 and i % each == 0 else "Continue seamlessly, do not repeat or summarise. ") + end)
        part = _sized(job, user, per, body, style)
        if words <= SHARPEN_MAX:
            job.step(f"Schärfe die Pointen {i + 1} von {total}", i + 0.5, total)
            part = _sharpen_section(job, user, part, per, body, style)
        body = _join(body, part)
        job.show(body)
    if epilogue:
        job.step(f"Schreibe Abschnitt {total} von {total}", total - 1, total)
        per = max(40, words - count_words(body))
        user = (f"{head}The post ends like this:\n...{tail(body, 200)}\n\n"
                f"Now write ONLY what the author added to the post later, about {per} words in total:\n"
                "- one paragraph that starts with \"EDIT:\" (a few hours later: reacts to the comments, adds a detail that "
                "changes the picture)\n"
                "- then one or two paragraphs, the first starting with \"UPDATE:\" (days later: what happened next, how "
                "the conflict ends, a strong last line).\nDo not repeat the post.")
        body = _join(body, _with_labels(_sized(job, user, per, body, style)))
        job.show(body)
    return body


SHARPEN_MAX = 900       # Wörter: bei längeren Storys würde das Schärfen zu lange dauern


def _sharpen_section(job, user, draft, words, before, style):
    new = ask(job, style, f"{user}\n\nThis is your first draft of the section:\n<text>\n{draft}\n</text>\n\n{CHECKS}"
              f"Keep the plot. Write about {words} words. Answer only with the section.", words, prefix=before + "\n\n" if before else "")
    new = re.sub(r"</?text>", "", new).strip()
    return new if 0.75 * words <= count_words(new) <= 1.25 * words else draft


def _ideas(job, style, idea, kind="reddit", steps=3):
    """Der Plan für eine Story: wenige Zeilen, die der Schreibschritt danach umsetzt. {} ohne brauchbare Antwort."""
    job.step("Sammle Ideen")
    text, three = {"type": "string"}, {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3}
    fields = {"conflict": text, "escalation": three, "endings": three, "best_ending": {"type": "integer", "enum": [1, 2, 3]},
              "opening_line": text, "last_line": text}          # in dieser Reihenfolge: erst die Handlung, dann die Sätze
    if kind == "whatif":        # der Witz entsteht aus echtem Wissen und aus den Leuten, die zuschauen
        fields = {"facts": three, "locals": text, **fields, "escalation": {**three, "minItems": steps, "maxItems": steps}, "title": text}
        del fields["last_line"]                                 # die Pointe ergibt sich hier aus dem Ende
        guide = ("facts: three true and well-known facts about the topic that you are completely sure of, among them how it really works "
                 "with simple means. locals: two people of that place with name and job, and the one stubborn opinion each of them has. "
                 f"conflict: {TASK}. escalation: {steps} everyday mishaps while building it, each one follows from a fact or from what one of "
                 "the locals does with it. endings: three different ways in which the finished thing is used for something completely "
                 "wrong or helps the wrong person. title: the what-if question.")
    else:
        guide = (f"conflict: {IDEAS['conflict']}. escalation: three events, each one is the logical result of the one before and turns "
                 "the situation around. endings: three different endings that follow from the conflict.")
    schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    try:
        data = ask_json(job, style, f"{idea}\n\nDo not write the story yet. First collect the ideas that make it worth watching, one "
                        f"short sentence each, in the language of the story. {guide} best_ending: the number of the ending that is the most "
                        f"surprising and still needs no explanation. opening_line: {IDEAS['opening_line']}. "
                        + ("" if kind == "whatif" else f"last_line: {IDEAS['last_line']}. ") + "Stay with the topic of the wish. Everything must "
                        "be easy to picture and could happen in real life, unless the wish says otherwise.", schema, max_tokens=1200,
                        temperature=0.7)
        data["ending"] = data["endings"][int(data["best_ending"]) - 1]
    except (llm.Cancelled, llm.Unavailable):
        raise
    except (llm.LLMError, IndexError, TypeError, ValueError):        # ohne Ideen geht es auch
        return {}
    return data


def _sharpen(job, form, title, body, language, words, parts=1):
    """Zweiter Blick mit den Augen der Zuschauer: unklare Stellen klären, flache Sätze durch Szene und Pointe ersetzen."""
    job.step("Schärfe die Pointen")
    user = (f"Language: {LANGUAGES[language]}\nThis is a first draft:\n<text>\n{title}\n\n{body}\n</text>\n\n"
            f"{CHECKS}5. The ending follows from the conflict. The last line is a punchline or an image, never a moral or a lesson.\n"
            + (f"6. The story is shown in {parts} episodes of equal length. Each one but the last stops at an open question. {CLIFF}\n" if parts > 1
               else "")
            + f"Keep the plot. Write about {words} words. Same answer format.")
    try:
        new = split_title(ask(job, form, user, words))
    except llm.BadAnswer:
        return title, body
    new = tuple(re.sub(r"</?text>", "", t).strip() for t in new)
    return new if 0.7 * words <= count_words(new[1]) <= 1.4 * words else (title, body)


def _plan_text(d):
    """Die Ideen als Notiz für den Schreibschritt."""
    keys = [("Facts", "facts"), ("People", "locals"), ("Conflict", "conflict"), ("What happens", "escalation"), ("Ending", "ending"),
            ("First sentence", "opening_line"), ("Last sentence", "last_line")]
    lines = [f"- {name}: {' / '.join(map(str, v)) if isinstance(v, list) else v}" for name, k in keys if (v := d.get(k))]
    return "Notes for the plot. Do not copy their wording: play them out as scenes in spoken language, with short direct "\
        "quotes, dry comments by the narrator and very short sentences in between:\n" + "\n".join(lines) if lines else ""


def _join(a, b):
    return f"{a}\n\n{b}".strip()


def _sized(job, user, words, before, style):
    """Ein Abschnitt; liegt die Länge weit daneben, ein zweiter Versuch, der bessere gewinnt."""
    prefix = before + "\n\n" if before else ""
    res = ask(job, style, user, words, prefix=prefix)
    if not 0.75 * words <= count_words(res) <= 1.25 * words:
        again = ask(job, style, f"{user}\n\nYour last try had {count_words(res)} words. It has to be about {words} words.",
                    words, prefix=prefix)
        res = min(res, again, key=lambda t: abs(count_words(t) - words))
    return res


PROOF = ("You are a careful proofreader and native speaker. Correct spelling, grammar, wrong or invented words, stray "
         "letters from other alphabets, wrong negations (German: 'keinen Millimeter', never 'nicht ein Millimeter') and sentences that say the opposite of what is meant. If a "
         "listener could not follow why something happens, make that sentence clear. If nobody would say a phrase "
         "that way, replace the whole phrase with what people really say. Change nothing else: same story, same order, same paragraphs, same length. "
         "Answer only with the corrected text.")
# Kyrillische Buchstaben, die lokale Modelle manchmal mitten in ein lateinisches Wort mischen
_LOOKALIKE = str.maketrans("авекмнопрстухдиіАВЕКМНОРСТХ", "abekmnoprctyxdiiABEKMHOPCTX")
CYRILLIC = {"ru", "uk", "bg", "sr", "mk", "be", "kk", "mn"}


def latin(text, language):
    """Ersetzt kyrillische Doppelgänger in Wörtern, die sonst lateinisch sind („aufgelauдen“)."""
    if language in CYRILLIC:
        return text
    return re.sub(r"\w+", lambda m: m[0].translate(_LOOKALIKE) if re.search(r"[A-Za-zÀ-ɏ]", m[0]) else m[0], text)


def proofread(job, text, language):
    """Zweiter Blick auf den fertigen Text, Block für Block. Weicht das Ergebnis zu stark ab, bleibt das Original."""
    blocks, out = [[]], []
    for p in re.split(r"\n\s*\n", text):
        if blocks[-1] and count_words(" ".join(blocks[-1])) + count_words(p) > 260:
            blocks.append([])
        blocks[-1].append(p)
    for i, b in enumerate(blocks):
        job.step("Lese Korrektur", i, len(blocks))
        old, words = "\n\n".join(b), count_words(" ".join(b))
        rest = "\n\n".join("\n\n".join(x) for x in blocks[i + 1:])
        labels = re.findall(r"(?m)^(EDIT|UPDATE): ", old)
        new = tidy(llm.chat(PROOF + " Keep the labels EDIT: and UPDATE:." * bool(labels), f"Language: {LANGUAGES[language]}\n<text>\n{old}\n</text>", max_tokens=words * 6 + 400,
                            temperature=0.2, on_text=lambda t: job.show(_join("\n\n".join(out), t + "\n\n" + rest)),
                            **hooks(job)))
        new = re.sub(r"</?text>", "", new).strip()
        same = re.findall(r"(?m)^(EDIT|UPDATE): ", new) == labels
        out.append(new if 0.85 * words <= count_words(new) <= 1.15 * words and same else old)
    return latin("\n\n".join(out), language)


TITLE_MAX = 130        # Zeichen


def short_title(job, title, body, language):
    """Ein Titel ist ein Satz. Was dahinter steht, gehört in die Story. Ist er immer noch zu lang, kürzt ihn das Modell."""
    m = re.match(r"(.{15,}?(?<!\d)(?<!\b[A-Za-z])(?<!\b[DMS]r)(?<!\bMrs)[.!?…]+[\"”“’»)]*)\s+(?=[\"„“«(]?[A-ZÄÖÜ])", title)
    if m:
        rest = title[m.end():].strip()
        title = m[1]
        if rest and rest.lower() not in body.lower():
            body = f"{rest} {body}"
    if len(title) > TITLE_MAX:
        new = tidy(llm.chat("You write short titles for story videos. Answer only with the title.",
                            f"Language: {LANGUAGES[language]}\nShorten this title to one sentence of at most 14 words, keep its "
                            f"form and meaning:\n<text>\n{title}\n</text>", max_tokens=80, temperature=0.3, **hooks(job)))
        new = re.sub(r"</?text>", "", new).strip().split("\n")[0].strip('"„“” ')
        title = new if 10 <= len(new) < len(title) else title
    return re.sub(r"(?<!\.)\.$", "", title), body


def without_title(title, body):
    """Der Titel wird schon vorgelesen. Wiederholt ihn der erste Satz, fällt der Satz weg."""
    plain = lambda t: re.sub(r"\W+", " ", t).strip().lower()     # noqa: E731
    first = re.match(r"\s*(.+?[.!?…]+[\"”“’»)]*)\s+(?=\S)", body, re.S)
    return body[first.end():] if first and plain(first[1]) == plain(title) else body


def _with_labels(text):
    """EDIT: und UPDATE: stehen immer am Absatzanfang, auch wenn das Modell sie vergisst oder anders schreibt."""
    text = re.sub(r"(?im)^\W*(edit|update)\b\s*\d*\s*[:.\-–]+\s*", lambda m: m[1].upper() + ": ", text.strip())
    paras = [p for p in re.split(r"\n\s*\n|\n(?=(?:EDIT|UPDATE): )", text) if p.strip()]
    if not any(p.startswith("EDIT: ") for p in paras) and not paras[0].startswith("UPDATE: "):
        paras[0] = "EDIT: " + paras[0]
    if len(paras) > 1 and not any(p.startswith("UPDATE: ") for p in paras):
        paras[1] = "UPDATE: " + paras[1]
    return "\n\n".join(paras)


# ---------------------------------------------------------------- Was steht im Wunsch?
_NUM = {w: i for i, ws in enumerate(("", "ein eine einen one", "zwei two", "drei three", "vier four", "fünf five", "sechs six",
                                     "sieben seven", "acht eight", "neun nine", "zehn ten")) for w in ws.split()}
_N = r"(\d+(?:[.,]\d+)?|" + "|".join(_NUM) + ")"
_AITA = re.compile(r"\b(?:aitah?|bida|wibta|am i the (?:asshole|a-?hole)|bin ich das (?:arschloch|a-?loch))\b", re.I)
_EDIT = re.compile(r"\b(?:edits?|updates?|nachtrag|nachträge)\b", re.I)


def _value(text):
    return float(_NUM.get(text.lower()) or text.replace(",", "."))


def read_wish(prompt, parts=0, part_seconds=60):
    """Längenangaben aus dem Wunsch („3 Parts, ca. 3 Minuten“). Sie gehen vor den Feldern der Oberfläche.
    Minuten zählen nur, wenn es erkennbar um die Videolänge geht und nicht um die Handlung.
    -> (Parts, Sekunden pro Part, stand etwas davon im Text?)"""
    prompt = re.sub(r"\b(ca|min|sek)\.", r"\1", prompt)      # der Punkt beendet hier keinen Satz
    m = re.search(rf"\b{_N}[\s-]*(?:parts?|teile[rn]?|folgen|episoden?|episodes)\b", prompt, re.I)
    want = int(_value(m[1])) if m else 0
    want = want if 1 <= want <= 10 else 0
    seconds = 0
    for m in re.finditer(rf"\b{_N}[\s-]*(min(?:\.|uten?|utes?|ütige[sr]?)?|sek(?:\.|unden)?|sec(?:onds?|s)?)(?!\w)", prompt, re.I):
        near = re.split(r"[.!?\n]", prompt[:m.start()])[-1][-30:] + " | " + re.split(r"[.!?,\n]", prompt[m.end():])[0][:20]
        if want or re.search(r"\b(?:ca|circa|länge|dauer|lang|long|length|video|vorlesen|vorgelesen|genug|insgesamt)\b", near,
                             re.I) or re.fullmatch(r"\W*", prompt[:m.start()] + prompt[m.end():]):
            seconds = _value(m[1]) * (60 if m[2].lower().startswith("min") else 1)
            break
    if not want and not seconds:
        return max(1, parts), part_seconds, False
    seconds = min(1800, max(15, seconds)) if seconds else 0
    n = want or parts or max(1, round(seconds / part_seconds))
    per = seconds / n if seconds else part_seconds
    if per > 180:                       # längere Parts kann die Oberfläche nicht einstellen
        n = min(10, -int(-seconds // 180))
        per = min(180, seconds / n)
    return n, max(15, round(per)), True


def write_story(prompt, seconds_total, parts=1, language="English", channel="", job=None, speed=None, kind="reddit", shape="", voice=""):
    """seconds_total: Länge aller Parts zusammen, mit Titel und Ansagen. kind: Erzählweise aus STYLES.
    shape: fester Aufbau aus einem Preset, zusätzlich zum Wunsch."""
    job = job or NullJob()
    language = lang_code(language)
    parts = max(1, int(parts or 1))
    short = seconds_total / parts <= 45      # bei kurzen Parts frisst ein langer Titel zu viel Zeit
    title_words = 9 if short else 14
    wps = words_per_second(language, speed, voice)
    words = max(35 * parts, int((seconds_total - _overhead("", parts, lambda _: title_words / wps)) * wps))

    def ratio(title, body):
        """Geschätzte Länge des ganzen Videos im Verhältnis zur gewünschten."""
        def secs(t):
            return spoken_seconds(t, language, speed, voice)
        return (secs(body) + _overhead(title, parts, secs)) / seconds_total
    wish = f"{shape}\n{prompt}"
    style = style_for(kind, f"{channel}\n{wish}", language)
    epilogue = kind == "reddit" and bool(_EDIT.search(wish))
    rules = [f"Wish of the creator (follow it; numbers about length are already taken care of): {prompt}"]
    if shape:
        rules.append(f"Structure of the whole story:\n{shape}")
    if _AITA.search(wish):
        rules.append("Write it exactly like a post on r/AmItheAsshole: the title asks "
                     + ("„Bin ich das Arschloch, weil …?“" if language == "de" else "\"AITA for ...?\"" if language == "en"
                        else "\"Am I the asshole for ...?\" in the language of the story")
                     + ". First the background with age and relationship of the people, then the conflict with direct speech, "
                       "then why others are angry at the author. Both sides must have a point, so that viewers argue about it.")
    if parts > 1:
        rules.append(f"The video has {parts} parts of about equal length. End every part except the last on a cliffhanger.")
    extra = "\n".join(rules)
    idea = f"Channel: {channel}\nLanguage: {LANGUAGES[language]} (title and story)\nLength: about {words} words.\n{extra}"

    def finish(title, body):
        if language == "de" and _AITA.search(wish):
            title = _aita_de(title)
            body = re.sub(r"\b(?:die|der|das) Arschlose\b", "das Arschloch", body)
        title, body = short_title(job, title, body, language)
        body = without_title(title, body)
        # lokale Modelle machen außerhalb des Englischen noch Sprachfehler
        if llm.is_local() and language != "en":
            body = proofread(job, body, language)
        return latin(title, language), body

    # „Was wäre, wenn“ wird Abschnitt für Abschnitt witziger, in einem Rutsch zählt das Modell nur auf, was passiert.
    if words <= ((180 if kind == "whatif" else 300) if llm.is_local() else 4000) and not epilogue:
        form = (f"{style}\nAnswer format: the title on the first line (one sentence, at most {title_words} words), then an empty "
                "line, then the story.")
        if parts > 1:
            idea += (f" Each of the {parts} episodes has about {round(words / parts)} words; the last sentence of an episode opens a "
                     "question or a danger, and the answer comes in the next one. Do not number or announce the episodes. " + CLIFF)
        idea = f"{idea}\n\n{_plan_text(_ideas(job, style, idea, kind))}".strip()
        job.step("Schreibe Story")
        best = split_title(ask(job, form, idea, words))
        best = _sharpen(job, form, *best, language, words, parts)
        for _ in range(2):                  # höchstens zweimal nachbessern, der beste Versuch gewinnt
            r = ratio(*best)
            if 0.88 <= r <= 1.1:
                break
            have = count_words(best[1])
            goal = max(30, round(have - (r - 1) * seconds_total * wps))
            how = "Leave out side details, keep the hook, the turning points and the ending" if goal < have else \
                "Add concrete details and dialogue, no new storyline"
            with contextlib.suppress(llm.BadAnswer):
                again = split_title(ask(job, form, f"{idea}\n\nThis is your draft:\n<text>\n{best[0]}\n\n{best[1]}\n</text>\n\n"
                                        f"It has {have} words, but it must have {goal}. {how}. Write the whole story again with "
                                        f"about {goal} words, without counting the title.", words))
                again = tuple(re.sub(r"</?text>", "", t).strip() for t in again)
                best = min(best, again, key=lambda b: abs(ratio(*b) - 1))
        return finish(*best)
    size = (180 if kind == "whatif" else 420) if llm.is_local() else 1500
    n = max(1, round(words * (0.72 if epilogue else 1) / size))
    if parts > 1:                       # Abschnitte passend zu den Parts, damit die Cliffhanger stimmen
        n = parts * max(1, round(words / parts / size))
    n = max(n, 2)
    if kind == "whatif":
        job.step("Sammle Ideen", 0, n)
        data = _ideas(job, style, idea, kind, max(3, n))
        if data:
            steps = data.pop("escalation")
            beats = [" Then: ".join(steps[round(len(steps) * i / n):round(len(steps) * (i + 1) / n)]) for i in range(n)]
            beats[-1] += f" The end: {data['ending']}"
            return finish(data["title"].strip().strip('"„“” '),
                          write_long(job, {**data, "people_and_places": data.pop("locals"), "beats": beats}, words, language, extra,
                                     False, style, parts))
    job.step("Plane den Ablauf", 0, n + epilogue)
    end = ("the last beat ends unresolved with the question to the readers; the resolution comes later in an update"
           if epilogue else "the resolution only in the last beat")
    episodes = "" if parts < 2 else (f" The {n} beats form {parts} episodes of {n // parts} each. The last beat of every episode except "
                                     "the last one ends on a cliffhanger: something is discovered, goes wrong or is about to happen, "
                                     f"and the outcome comes only in the next beat. {CLIFF}")
    outline = ask_json(job, style, f"{idea}\n\nDo not write the story yet. Plan it: the title (one sentence, at most {title_words} words), the people "
                       f"and places (names, ages, roles), and exactly {n} beats. Each beat is one or two sentences on "
                       f"what happens. Every beat turns the situation around ('but', 'so', never 'and then'), with rising tension and {end}.{episodes}\n"
                       f"The other fields: {idea_guide(kind)}", OUTLINE, check=_need_beats)
    outline["beats"] = [b for b in outline["beats"] if b.strip()][:n]
    return finish(outline["title"].strip().strip('"„“” '), write_long(job, outline, words, language, extra, epilogue, style, parts))


def _aita_de(title):
    """„Bin ich die Arschlose, weil …“ und ähnliche Erfindungen des Modells: feste Frage davor."""
    return re.sub(r"^\W*bin ich (?:hier )?(?:das|die|der)?\s*[\w-]+(?: [\w-]+)?,? (weil|wenn|dass)\b", r"Bin ich das Arschloch, \1", title.strip(), flags=re.I)


def _need_beats(d):
    if not [b for b in d["beats"] if isinstance(b, str) and b.strip()]:
        raise ValueError("kein Ablauf")


def parse_own_text(text):
    """Eigener Text: erste Zeile = Titel, Rest = Story."""
    lines = [l for l in text.strip().split("\n")]
    if len(lines) < 2:
        raise ValueError("Bitte erste Zeile = Titel, danach die Story")
    return lines[0].strip(), "\n".join(lines[1:]).strip()
