"""Schreibt aus deinem eigenen Prompt eine fertige Story (Titel + Text) in passender Länge.
Benutzt das eingestellte Sprachmodell (rvf/llm.py), normalerweise lokal. Lange Storys entstehen Abschnitt für Abschnitt,
weil lokale Modelle in einem Rutsch zu kurz schreiben."""
import re

from . import lang as langs
from . import llm
from .textproc import tail

WORDS_PER_SECOND = 2.7   # Kokoro bei Tempo ~1.15
LANGUAGES = langs.LLM_NAMES

STYLE = ("You write gripping first-person stories in the style of popular Reddit story posts, to be read aloud by a "
         "narrator in a short video. Plain spoken language, short sentences, concrete details, dialogue in quotes, a "
         "strong hook in the first sentence and a satisfying ending. Paragraphs of 2 to 4 sentences. "
         "No markdown, no headings, no hashtags, no emojis, no comments about your work. "
         "In German: natural everyday German as people really speak it, correct grammar (articles, gender, cases), never word-for-word English phrasing.")

# „Was wäre, wenn du …“: ein Erzähler spricht die Zuschauer an, die Figuren im Bild reden nicht.
WHATIF = ("You write funny explainer scripts of the kind 'What if you had to ...', to be read aloud by one narrator in a short video. "
          "Always present tense, always addressing the viewer directly as 'you' (German: informal 'du', never 'Sie'), never 'I', no "
          "dialogue lines. Short dry sentences of 5 to 14 words, a joke in every third sentence, understatement, lists of three. "
          "Structure: the title is the what-if question itself (German: \"Was wäre, wenn du ...?\"). Then a dry joke about how "
          "unprepared the viewer is, the place and time, three things that are missing, the one advantage the viewer has, a first "
          "attempt that works a little, a second attempt with real materials step by step, a setback, and as the last sentence an "
          "open question. Every technical, historical and scientific fact must be true. If you are not sure about a fact, leave it "
          "out. Never invent numbers. No markdown, no headings, no hashtags, no emojis, no comments about your work. "
          "In German: natural everyday German as people really speak it, correct grammar, never word-for-word English phrasing.")
STYLES = {"reddit": STYLE, "whatif": WHATIF}

OUTLINE = {"type": "object", "properties": {
    "title": {"type": "string"}, "people_and_places": {"type": "string"},
    "beats": {"type": "array", "items": {"type": "string"}}},
    "required": ["title", "people_and_places", "beats"], "additionalProperties": False}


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


def ask(job, system, user, words, prefix="", temperature=1.0):
    """Fließtext vom Modell, mit Live-Anzeige. words = erwartete Länge (begrenzt Endlosschleifen)."""
    return tidy(llm.chat(system, user, max_tokens=int(words * 6 + 400), temperature=temperature,
                         on_text=lambda t: job.show(prefix + t), cancelled=job.cancelled,
                         on_wait=lambda: job.step("Warte, bis das Video fertig gerendert ist")))


def ask_json(job, system, user, schema, check=None, max_tokens=4000, temperature=0.7):
    return llm.chat_json(system, user, schema, check=check, max_tokens=max_tokens, temperature=temperature,
                         cancelled=job.cancelled,
                         on_wait=lambda: job.step("Warte, bis das Video fertig gerendert ist"))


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
        raise llm.LLMError("Das Modell hat keine vollständige Story geliefert. Bitte noch einmal versuchen.")
    return re.sub(r"^(title|titel)\s*:\s*", "", first.strip(), flags=re.I).strip('"„“” '), rest.strip()


def write_long(job, outline, words, language, extra="", style=STYLE):
    """Schreibt eine Story Abschnitt für Abschnitt nach einem Ablaufplan."""
    beats, body = outline["beats"], ""
    per = max(80, round(words / len(beats)))
    plan = "\n".join(f"{i + 1}. {b}" for i, b in enumerate(beats))
    for i, beat in enumerate(beats):
        job.step(f"Schreibe Abschnitt {i + 1} von {len(beats)}", i, len(beats))
        last = i == len(beats) - 1
        user = (f"Language: {LANGUAGES[language]}\nTitle: {outline['title']}\n"
                f"People and places: {outline['people_and_places']}\n{extra}\n\nOutline of the whole story:\n{plan}\n\n")
        if body:
            user += f"The story so far ends like this:\n...{tail(body, 130)}\n\n"
        user += (f"Now write ONLY section {i + 1} ({beat}), about {per} words. "
                 + ("Start with the hook. " if i == 0 else "Continue seamlessly, do not repeat or summarise. ")
                 + ("Bring the story to a satisfying end." if last else "Stop after this section, do not end the story yet."))
        body = (body + "\n\n" + ask(job, style, user, per, prefix=body + "\n\n" if body else "")).strip()
        job.show(body)
    return body


def write_story(prompt, seconds_total, parts=1, language="English", channel="", job=None, kind="reddit", shape=""):
    """kind: Erzählweise aus STYLES. shape: Aufbau der Story (Presets), zusätzlich zur Idee."""
    job, style = job or NullJob(), STYLES[kind]
    language = lang_code(language)
    words = max(60, int(seconds_total * WORDS_PER_SECOND))
    part_hint = (f"It will be cut into {parts} parts, so build a cliffhanger near every 1/{parts} of the text."
                 if parts and parts > 1 else "")
    idea = (f"Channel: {channel}\nLanguage: {LANGUAGES[language]} (title and story)\nLength: about {words} words.\n"
            f"{part_hint}\n\n" + (f"Structure:\n{shape}\n\n" if shape else "") + f"Story idea from the creator:\n{prompt}")
    # Mit Aufbau und mehreren Parts in Abschnitten schreiben: nur so trifft ein lokales Modell Länge und Cliffhanger.
    if words <= (700 if llm.is_local() else 4000) and not (shape and parts > 1 and llm.is_local()):
        job.step("Schreibe Story")
        return split_title(ask(job, style + "\nAnswer format: the title on the first line, then an "
                                            "empty line, then the story.", idea, words))
    n = max(2, round(words / (420 if llm.is_local() else 1500)))
    if shape:
        n = parts * max(1, round(words / parts / 260)) if parts > 1 else n     # Abschnitte enden dort, wo ein Part endet
    job.step("Plane den Ablauf", 0, n)
    outline = ask_json(job, style, f"{idea}\n\nDo not write the story yet. Plan it: the title, the people "
                       f"and places (names, ages, roles), and exactly {n} beats. Each beat is one or two sentences on "
                       "what happens, with rising tension and the resolution only in the last beat.", OUTLINE,
                       check=_need_beats)
    return outline["title"].strip(), write_long(job, outline, words, language, "\n".join(x for x in (part_hint, f"Structure:\n{shape}" if shape else "") if x),
                                                    style)


def _need_beats(d):
    if not [b for b in d["beats"] if isinstance(b, str) and b.strip()]:
        raise ValueError("kein Ablauf")


def parse_own_text(text):
    """Eigener Text: erste Zeile = Titel, Rest = Story."""
    lines = [l for l in text.strip().split("\n")]
    if len(lines) < 2:
        raise ValueError("Bitte erste Zeile = Titel, danach die Story")
    return lines[0].strip(), "\n".join(lines[1:]).strip()
