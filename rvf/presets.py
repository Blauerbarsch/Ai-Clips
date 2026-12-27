"""Fertige Presets: Thema, Aufbau, Länge, Parts, Stil, Stimme, Sprache und Profil mit einem Klick, ohne eigenen Prompt.

catalog(base)              Liste aller Presets (eingebaute und eigene) für Oberfläche und Planer
job(base, cfg, id, ...)    schreibt mit dem Sprachmodell eine neue Story und liefert die Felder für POST /api/render

Eingebaute Presets stehen unten in BUILTIN, eigene in stories/presets.json (bleibt beim Aktualisieren erhalten).
Ein leeres Thema heißt Zufallsthema. Damit sich Videos nicht gleichen, merkt sich AI Clips die letzten Themen
und würfelt zu jedem Thema ein paar Zutaten dazu."""
import json
import os
import random
import threading
import uuid

from . import lang as langs
from . import clips, jobs, llm, storygen, styles

_LOCK = threading.RLock()
KINDS = {"reddit": "Reddit-Story (Ich-Erzähler)", "whatif": "Was wäre, wenn (du-Erzähler)", "stadt": "In dieser Stadt (verrückte Regel)"}

AITA = """Erfundener Beitrag aus r/AmItheAsshole mit Edit und Update. Ein Alltagsstreit in Familie, Freundeskreis oder Arbeit.
1. Der Beitrag: wer beteiligt ist, der Streit wächst in konkreten Szenen, was die Hauptperson getan hat, die Frage an die Leser.
2. EDIT: Antwort auf die Kommentare, dabei kommt ein Detail heraus, das alles verändert.
3. UPDATE: Ein paar Tage später, jemand aus der Familie hat den Beitrag gefunden. Die Wendung und wie es ausging."""

# group = Überschrift in „Erstellen“. visual, parts und part_seconds sind nur Vorschläge, es gilt die Auswahl in der Oberfläche.
BUILTIN = [
    {"id": "aita-edits", "group": "Streit und Rache", "name": "AITA mit Edit und Update", "text": "Streit mit Edit und Update am Ende.",
     "profile": "drama", "subreddit": "AmItheAsshole/BIDA", "visual": "cartoon", "parts": 3, "part_seconds": 60, "shape": AITA,
     "topics": ["Die Schwester will das Hochzeitsdatum der Erzählerin übernehmen", "Der Bruder zieht ohne zu fragen wieder bei den Eltern ein und bekommt das Zimmer der Erzählerin",
                "Die beste Freundin verlangt Geld für ein Geburtstagsgeschenk zurück", "Der Partner hat den Familienurlaub heimlich auch für seine Mutter gebucht",
                "Jemand sagt beim Familienessen die Wahrheit über das Lieblingsrezept der Oma", "Die Mitbewohnerin vermietet das Zimmer der Erzählerin über das Wochenende",
                "Ein Erbstück wurde verkauft, um ein Auto zu bezahlen", "Die Schwägerin verkündet ihre Schwangerschaft auf einer fremden Hochzeit",
                "Der Nachbar lädt seine Gäste in den Garten der Erzählerin ein", "Die Eltern haben das gesparte Studiengeld für das Geschwisterkind ausgegeben",
                "Der Freund lässt immer die anderen im Restaurant bezahlen", "Die Erzählerin sagt am Tag davor als Trauzeugin ab"]},
    {"id": "aita-kurz", "group": "Streit und Rache", "name": "AITA kurz", "text": "Ein kleiner Streit, eine klare Frage an die Zuschauer.",
     "profile": "drama", "subreddit": "AmItheAsshole/BIDA", "visual": "stick", "parts": 1, "part_seconds": 60,
     "shape": "Kurzer erfundener Beitrag aus r/AmItheAsshole. Der Titel beginnt mit „BIDA“ (auf Englisch „AITA“). Ein absurder Alltagsstreit, eine Eskalation, ein guter Konter. Der letzte Satz fragt die Leser, wer recht hat.",
     "topics": ["Jemand isst dem anderen immer den letzten Joghurt weg", "Ein Gast bringt seinen Papagei mit zum Abendessen", "Die Freundin benennt ihre Katze nach dem Chef des Erzählers",
                "Ein Sitzplatz im Zug, den jemand nicht hergeben will", "Der Mitbewohner duscht jeden Morgen eine Stunde", "Jemand verrät das Ende einer Serie",
                "Ein Geschenk wird vor allen Gästen weiterverschenkt", "Die Kollegin feiert jeden Monat Geburtstag", "Der Bruder behauptet, er habe selbst gekocht",
                "Jemand meldet die Erzählerin heimlich zum Karaoke an"]},
    {"id": "rache", "group": "Streit und Rache", "name": "Süße Rache", "text": "Jemand treibt es zu weit und bekommt es elegant zurück.",
     "profile": "revenge", "subreddit": "pettyrevenge", "visual": "cartoon", "parts": 2, "part_seconds": 60,
     "shape": "Harmlose, aber schlaue Rache. Erst die nervige Person und drei konkrete Dinge, die sie getan hat, dann der Plan, dann die Rache Schritt für Schritt, dann die Folgen. Niemand wird verletzt, nichts ist verboten.",
     "topics": ["Der Nachbar parkt immer in der Einfahrt", "Eine Kollegin schmückt sich mit fremder Arbeit", "Der Mitbewohner isst alles aus dem Kühlschrank", "Ein Vermieter repariert nie etwas",
                "Jemand klaut jeden Tag das Paket der Nachbarn", "Ein Fitnessstudio lässt niemanden kündigen", "Der Schwager leiht sich Werkzeug und gibt es nie zurück",
                "Ein Nachbar mäht jeden Sonntag um sieben Uhr den Rasen", "Ein Onlinehändler schickt immer das Falsche", "Die Ex behält das Netflix-Passwort"]},
    {"id": "chef-wortlich", "group": "Arbeit und Kunden", "name": "Chef beim Wort genommen", "text": "Eine dumme Regel wird genau befolgt, bis sie nach hinten losgeht.",
     "profile": "worklife", "subreddit": "MaliciousCompliance", "visual": "stick", "parts": 1, "part_seconds": 75,
     "shape": "Der Chef stellt eine dumme Regel auf. Die Erzählerin warnt einmal und befolgt sie dann ganz genau. Das geht für den Chef spektakulär nach hinten los. Am Ende die neue Regel oder ein trockener letzter Satz.",
     "topics": ["Jede Pause muss auf die Minute aufgeschrieben werden", "Ab sofort darf nur noch der Chef das Lager aufschließen", "Alle Fragen nur noch schriftlich", "Niemand darf mehr Überstunden machen, auch nicht im Notfall",
                "Jeder Kunde muss genau nach Skript begrüßt werden", "Homeoffice nur mit eingeschalteter Kamera", "Es darf nur noch auf Papier bestellt werden", "Firmenautos dürfen nicht schneller als 80 fahren",
                "Jede Ausgabe über fünf Euro braucht drei Unterschriften", "Schilder müssen immer wörtlich genommen werden"]},
    {"id": "kunde-hoelle", "group": "Arbeit und Kunden", "name": "Kunde aus der Hölle", "text": "Absurde Kunden, trockene Antworten.",
     "profile": "worklife", "subreddit": "TalesFromRetail", "visual": "pov", "parts": 1, "part_seconds": 60,
     "shape": "Lustige Geschichte aus Laden oder Service. Ein dreister Kunde mit absurder Forderung, kurzer Dialog hin und her, es wird immer absurder, dann eine unerwartete Pointe, bei der der Kunde verliert.",
     "topics": ["Ein Kunde will gebrauchte Kerzen umtauschen", "Im Hotel beschwert sich jemand über das laute Meer", "Jemand will im Tierheim ein Tier zur Probe", "Ein Gast bestellt Wasser ohne Kohlenhydrate",
                "Eine Kundin will Rabatt, weil sie Influencerin ist", "Jemand ruft die Technik an, weil der Bildschirm dunkel ist", "Ein Kunde will Schnee zurückgeben", "Jemand streitet mit dem Selbstbedienungsautomaten",
                "Ein Gast bringt sein eigenes Essen mit ins Restaurant", "Eine Kundin verlangt den Chef, und der steht vor ihr"]},
    {"id": "tifu", "group": "Peinlich und dramatisch", "name": "Heute Mist gebaut", "text": "Peinlich, peinlicher, am peinlichsten.",
     "profile": "tifu", "subreddit": "tifu", "visual": "cartoon", "parts": 1, "part_seconds": 60,
     "shape": "Erfundener Beitrag aus r/tifu. Der Titel beginnt mit „TIFU, weil“ (auf Englisch „TIFU by“). Ein kleiner Leichtsinn, dann eine Kette peinlicher Folgen, jede schlimmer als die davor. Selbstironisch erzählt, am Ende die Lage danach.",
     "topics": ["Eine Nachricht im falschen Gruppenchat", "Der falsche Koffer am Flughafen", "Ein Selbstbräuner vor dem Vorstellungsgespräch", "Eingeschlafen in der Videokonferenz", "Aus Versehen die Hochzeit von Fremden besucht",
                "Das Mikrofon war die ganze Zeit an", "Im falschen Auto auf den Partner gewartet", "Den Hund der Nachbarn für den eigenen gehalten", "Ein Haarschnitt nach Anleitung aus dem Internet", "Dem neuen Chef das Trinkgeld gegeben"]},
    {"id": "grusel", "group": "Grusel und Weltraum", "name": "Gruselnacht", "text": "Langsam steigende Angst mit Schreckmoment und offenem Ende.",
     "profile": "creepy", "subreddit": "LetsNotMeet", "visual": "shadow", "parts": 3, "part_seconds": 60,
     "shape": "Unheimliche Begegnung, die wirklich passiert sein könnte. Beginnt mit einem normalen Abend, dann kleine Details, die nicht stimmen, dann der Moment, in dem die Erzählerin versteht. Kein Blut. Am Ende ein letztes Detail, das schlimmer ist als alles davor.",
     "topics": ["Jemand klopft jede Nacht um drei Uhr an die Tür", "Das Babyfon überträgt eine fremde Stimme", "Eine Nachtschicht an der einsamen Tankstelle", "Auf alten Fotos steht immer derselbe Mann im Hintergrund", "Der Nachbar gegenüber winkt, aber die Wohnung steht leer",
                "Die Navigation führt immer wieder zum selben Haus", "Schritte auf dem Dachboden der neuen Wohnung", "Ein Anhalter, der den Namen der Fahrerin kennt", "Eine Nachricht vom eigenen Handy", "Der letzte Zug hat einen Wagen zu viel"]},
    {"id": "hfy", "group": "Grusel und Weltraum", "name": "Menschen im All", "text": "Aliens staunen, was Menschen alles fertigbringen.",
     "profile": "hfy", "subreddit": "HFY", "visual": "cartoon", "parts": 2, "part_seconds": 60,
     "shape": "Lustige und warmherzige Science-Fiction, erzählt in der Ich-Form von einem Alien oder Roboter, der mit Menschen arbeitet. Die Aliens halten etwas für unmöglich, das auf der Erde normal ist. Der Mensch macht es trotzdem und rettet den Tag. Rührender oder trockener letzter Satz.",
     "topics": ["Ein Mensch repariert das Schiff mit Klebeband", "Die Aliens lernen, was Kaffee mit Menschen macht", "Ein Mensch adoptiert ein gefährliches Tier an Bord", "Die Crew erlebt zum ersten Mal einen Wetteinsatz unter Menschen",
                "Menschen feiern Weihnachten auf einer Raumstation", "Ein Mensch schläft mitten im Alarm weiter", "Die Aliens testen, wie lange Menschen laufen können", "Ein Mensch verhandelt mit Piraten um das Mittagessen",
                "Die Crew findet heraus, dass Menschen freiwillig scharf essen", "Ein Mensch entschuldigt sich bei einem Putzroboter"]},
    {"id": "waswaere-zeitreise", "group": "Was wäre, wenn", "name": "Was wäre, wenn: Zeitreise", "text": "Du landest in der Vergangenheit und musst etwas erfinden. Lustig und mit echtem Wissen.",
     "kind": "whatif", "profile": "whatif", "subreddit": "What if/Was wäre, wenn", "visual": "stick", "parts": 2, "part_seconds": 90,
     "shape": "Du wachst in der Vergangenheit auf und hast nur dein Schulwissen. Der erste Versuch klappt ein bisschen, beeindruckt aber niemanden. Der zweite Versuch benutzt nur Material, das es dort und damals wirklich gab, und klappt halb.",
     "topics": ["Du musst im Mittelalter einen Kühlschrank bauen", "Du musst im Jahr 1300 eine Brille erfinden", "Du musst im alten Rom Papier herstellen", "Du musst in der Steinzeit eine Uhr bauen", "Du musst im Jahr 1100 Schokolade machen",
                "Du musst im Mittelalter Seife herstellen", "Du musst bei den Wikingern einen Kompass bauen", "Du musst im Jahr 1500 ein Fahrrad bauen", "Du musst im alten Ägypten ein Eis machen", "Du musst im Jahr 1000 den Buchdruck erfinden"]},
    {"id": "waswaere-ueberleben", "group": "Was wäre, wenn", "name": "Was wäre, wenn: Überleben", "text": "Eine verrückte Lage, Schritt für Schritt durchgespielt.",
     "kind": "whatif", "profile": "whatif", "subreddit": "What if/Was wäre, wenn", "visual": "cartoon", "parts": 1, "part_seconds": 90,
     "shape": "Die Lage der Reihe nach durchspielen: erste Minute, erster Tag, erste Woche, viel später. Zu jedem Schritt eine echte Tatsache und ein Witz.",
     "topics": ["Die Sonne geht für eine Woche aus", "Du bist einen Tag lang nur zehn Zentimeter groß", "Die Schwerkraft ist plötzlich halb so stark", "Du musst eine Nacht allein im Dschungel verbringen", "Alle Menschen schlafen ein, nur du nicht",
                "Das Internet fällt für einen Monat aus", "Du sitzt allein auf einer Insel mit einem Huhn", "Du könntest mit Tieren sprechen, aber sie sind unhöflich", "Es regnet ein Jahr lang ohne Pause", "Du wachst auf dem Mond auf"]},
    {"id": "stadt-regel", "group": "In dieser Stadt", "name": "In dieser Stadt: verrückte Regel", "text": "In dieser Stadt machen alle dasselbe. Nur einer nicht. Der Trend aus TikTok, mit eigenen Figuren.",
     "kind": "stadt", "profile": "stadt", "subreddit": "In this town/In dieser Stadt", "visual": "stadt", "parts": 1, "part_seconds": 45,
     "shape": "Die Regel gilt für alle in der Stadt, nur die Hauptfigur hält sich nicht daran. Die Stadt drängt sie, mitzumachen. Am Ende rettet genau das, was sie anders macht, allen den Tag, oder die ganze Stadt macht es ihr nach und übertreibt es.",
     "topics": ["In dieser Stadt laufen alle rückwärts", "In dieser Stadt darf niemand niesen", "In dieser Stadt tanzen alle, sobald es klingelt", "In dieser Stadt flüstern alle", "In dieser Stadt trägt jeder einen Kochtopf auf dem Kopf",
                "In dieser Stadt hat jeder einen Zwilling", "In dieser Stadt schlafen alle um sechs Uhr abends ein", "In dieser Stadt bezahlt man mit Komplimenten", "In dieser Stadt sagt niemand die Wahrheit über Omas Suppe",
                "In dieser Stadt wächst bei jeder Lüge der Hut", "In dieser Stadt darf niemand als Erster gehen", "In dieser Stadt klatschen alle, wenn jemand etwas fallen lässt"]},
    {"id": "stadt-riese", "group": "In dieser Stadt", "name": "In dieser Stadt: der Riese", "text": "Über den Häusern schläft ein Riesentier, und niemand darf es wecken.",
     "kind": "stadt", "profile": "stadt", "subreddit": "In this town/In dieser Stadt", "visual": "stadt", "parts": 2, "part_seconds": 45,
     "shape": "Mitten in der Stadt schläft ein haushohes Tier, das im Thema genannt ist. Es ist immer nur dieses eine. Alle leben nach strengen Regeln, damit es nicht aufwacht. Eine Kleinigkeit weckt es. Was das Riesentier dann wirklich will, ist harmlos und komisch.",
     "topics": ["In dieser Stadt schläft eine Riesenente, und niemand darf quaken", "In dieser Stadt schläft eine Riesenkatze, und niemand darf eine Dose öffnen", "In dieser Stadt schläft ein Riesenbaby, und alle gehen auf Zehenspitzen",
                "In dieser Stadt schläft ein Riesenhamster, und niemand darf knuspern", "In dieser Stadt bewacht eine Riesenente das Schwimmbad", "In dieser Stadt sucht eine Riesenkatze einen Schlafplatz",
                "In dieser Stadt hat ein Riesenbaby seinen Schnuller verloren", "In dieser Stadt sammelt ein Riesenhamster alle Autos"]},
    {"id": "film-grusel", "group": "Film", "name": "Film: die unheimliche Regel", "text": "Eine kurze Gruselgeschichte als 3D-Trickfilm, mit einer Wendung im letzten Satz.",
     "profile": "creepy", "subreddit": "shortscarystories", "visual": "film", "parts": 1, "part_seconds": 40,
     "shape": "Eine einzige Nacht an einem einzigen Ort: Haus, Flur, Keller, Laden, Hotel, Straße oder Wald. Am Anfang steht eine einfache Regel oder etwas, das nicht stimmt. Sehr kurze Sätze, in jedem passiert etwas Sichtbares: klopfen, schleichen, eine Nachricht lesen, sich umdrehen, das Licht geht aus. Höchstens drei Personen. Der letzte Satz ändert alles und erklärt nichts. Kein Blut.",
     "topics": ["Es klopft jede Nacht zur selben Zeit an der Haustür", "Der Nachtwächter zählt die Puppen im Kaufhaus, und es ist eine zu viel", "Das Hotel hat ein Zimmer, das auf keinem Plan steht", "Die Nachbarin winkt jeden Abend, aber das Haus ist leer",
                "Auf dem Handy ist ein Foto vom schlafenden Erzähler", "Im Keller brennt Licht, obwohl es keine Lampe gibt", "Mama ruft aus der Küche, aber Mama ist im Urlaub", "Im Wald steht eine Haustür", "Der letzte Kunde im Laden bezahlt mit einem alten Familienfoto",
                "Im Schulflur geht nachts jemand auf und ab"]},
    {"id": "film-rache", "group": "Film", "name": "Film: kleine Rache", "text": "Jemand nimmt sich zu viel heraus und bekommt die passende Antwort. Als 3D-Trickfilm.",
     "profile": "revenge", "subreddit": "pettyrevenge", "visual": "film", "parts": 1, "part_seconds": 45,
     "shape": "Ein dreister Mensch aus Büro, Laden, Restaurant oder Nachbarschaft und eine Hauptperson, die ruhig bleibt. Sehr kurze Sätze, in jedem passiert etwas Sichtbares. Der Plan wird nicht erklärt, man sieht ihn. Am Ende fällt der andere über seine eigene Dreistigkeit.",
     "topics": ["Der Kollege isst jeden Tag das Mittagessen aus dem Kühlschrank", "Der Nachbar klaut Pakete vor der Tür", "Der Chef gibt die Idee als seine eigene aus", "Eine Kundin will ohne Kassenbon ihr Geld zurück", "Der Nachbar hört nachts laut Musik",
                "Ein Gast behauptet, ihm gehöre das Restaurant", "Die Mitbewohnerin nimmt sich ständig Geld aus der Dose", "Ein Mann setzt sich im Park immer auf denselben Platz und verjagt alle"]},
    {"id": "fruechte", "group": "Peinlich und dramatisch", "name": "Früchte-Drama", "text": "Liebe, Verrat und Eifersucht unter Früchten.",
     "profile": "drama", "subreddit": "relationships", "visual": "fruit", "parts": 2, "part_seconds": 45,
     "shape": "Eine Seifenoper, erzählt von einer Person: Liebe, Verrat, ein Geheimnis, eine dramatische Enthüllung vor allen. Stark übertrieben, kurze Sätze, am Ende von jedem Part ein Schock. Alle haben normale Namen, Früchte werden nicht erwähnt.",
     "topics": ["Eine Nachricht von der Falschen auf dem Handy des Freundes", "Der Verlobte hat einen Zwilling", "Die beste Freundin trägt den gleichen Ring", "Ein Geheimnis kommt auf der Geburtstagsfeier heraus", "Die Ex ist die neue Chefin",
                "Der Vaterschaftstest wird vor allen vorgelesen", "Der Bräutigam verschwindet eine Stunde vor der Hochzeit", "Ein Liebesbrief landet beim Nachbarn", "Die Schwester flirtet mit dem Freund", "Der reiche Freund ist gar nicht reich"]},
]

# Zufällige Zutaten, damit zwei Storys zum selben Thema verschieden werden
NAMES = ["Jana", "Milo", "Tarek", "Greta", "Pia", "Oskar", "Leyla", "Bruno", "Nele", "Emre", "Frieda", "Anton", "Marta", "Linus", "Rosa", "Kofi", "Ida", "Matteo", "Svenja", "Paul"]
PLACES = ["Kleingartenverein", "Hochhaus", "Dorf am See", "Campingplatz", "Bäckerei", "Schwimmbad", "Baumarkt", "Reihenhaus", "Zahnarztpraxis", "Flughafen", "Bibliothek", "Imbiss", "Musikschule", "Ferienhaus"]

LIMITS = {"parts": (1, 10), "part_seconds": (15, 180)}


def _file(base):
    return os.path.join(base, "stories", "presets.json")


def _history_file(base):
    return os.path.join(base, "cache", "preset_topics.json")


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, type(default)) else default
    except (OSError, ValueError):
        return default


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _full(p, own):
    out = {"kind": "reddit", "lang": "de", "format": "9:16 (Reels, TikTok, Shorts)", "quality": "1080p", "voice": "", "speed": "",
           "captions": True, "motion": "figures", "clips": clips.DEFAULT_CLIPS, "subreddit": "", "shape": "", "topics": [], **p, "own": own}
    out["group"] = "Eigene Presets" if own else p["group"]
    out["visual"] = styles.or_default(out["visual"])
    return out


def catalog(base):
    """Eigene Presets zuerst. Leere Stimme oder leeres Tempo heißt: die Stimme des Profils."""
    return [_full(p, True) for p in _read(_file(base), [])] + [_full(p, False) for p in BUILTIN]


def get(base, preset_id):
    p = next((p for p in catalog(base) if p["id"] == preset_id), None)
    if not p:
        raise RuntimeError("Dieses Preset gibt es nicht mehr.")
    return p


def _number(d, key):
    low, high = LIMITS[key]
    try:
        return min(high, max(low, int(float(d.get(key)))))
    except (TypeError, ValueError):
        raise RuntimeError("Bitte bei Parts und Sekunden eine Zahl eintragen.") from None


def save(base, cfg, d):
    """Eigenes Preset anlegen oder ändern. Aus einem eingebauten wird dabei immer eine eigene Kopie."""
    name = str(d.get("name") or "").strip()[:60]
    if not name:
        raise RuntimeError("Bitte gib dem Preset einen Namen.")
    if d.get("profile") not in cfg["profiles"]:
        raise RuntimeError("Dieses Profil gibt es nicht.")
    if d.get("lang") not in langs.LANGS:
        raise RuntimeError("Diese Sprache gibt es nicht.")
    topics = d.get("topics") or []
    topics = [t.strip()[:300] for t in (topics.splitlines() if isinstance(topics, str) else topics) if t.strip()][:200]
    shape = str(d.get("shape") or "").strip()[:3000]
    if not topics and not shape:
        raise RuntimeError("Bitte trage mindestens ein Thema oder einen Aufbau ein.")
    kind = d.get("kind") if d.get("kind") in KINDS else "reddit"
    with _LOCK:
        own = _read(_file(base), [])
        old = next((p for p in own if p["id"] == d.get("id")), None)
        p = {"id": old["id"] if old else "own-" + uuid.uuid4().hex[:8], "name": name, "kind": kind, "shape": shape, "topics": topics,
             "text": str(d.get("text") or "").strip()[:200], "profile": d["profile"], "lang": d["lang"],
             "subreddit": str(d.get("subreddit") or "").strip()[:60], "visual": styles.or_default(d.get("visual")),
             "parts": _number(d, "parts"), "part_seconds": _number(d, "part_seconds"), "captions": bool(d.get("captions", True)),
             "voice": str(d.get("voice") or ""), "speed": d.get("speed") or "", **dict(zip(("motion", "clips"), clips.choice(d)))}
        p.update({k: d[k] for k in ("format", "quality") if d.get(k)})
        own = [p if x["id"] == p["id"] else x for x in own] if old else [p] + own
        _write(_file(base), own)
    return _full(p, True)


def delete(base, preset_id):
    with _LOCK:
        _write(_file(base), [p for p in _read(_file(base), []) if p["id"] != preset_id])


def pick_topic(base, preset, rnd=random):
    """Zufallsthema, das zuletzt nicht dran war."""
    topics = preset["topics"]
    if not topics:
        return ""
    used = _read(_history_file(base), {}).get(preset["id"], [])
    return rnd.choice([t for t in topics if t not in used] or [t for t in topics if t != used[-1]] or topics)


def _remember(base, preset, topic):
    if topic not in preset["topics"]:
        return
    with _LOCK:
        data = _read(_history_file(base), {})
        used = [t for t in data.get(preset["id"], []) if t != topic] + [topic]
        data[preset["id"]] = used[-max(1, len(preset["topics"]) * 3 // 4):]
        _write(_history_file(base), data)


def _prompt(preset, topic, rnd=random):
    lines = [f"Topic: {topic}" if topic else "Topic: invent a fresh, surprising one that fits the structure."]
    if preset["kind"] == "reddit" and preset["profile"] != "hfy":
        lines.append(f"Names of the people: {' and '.join(rnd.sample(NAMES, 2))}, unless the topic gives other names. "
                     f"If the topic does not suggest a place of its own: {rnd.choice(PLACES)}.")
    return "\n".join(lines)


def adjust(p, settings):
    """Preset mit den Werten, die in „Erstellen“ rechts stehen. Fehlende oder unbekannte Werte bleiben wie im Preset."""
    s = settings or {}
    out = {**p, **{k: s[k] for k in ("profile", "voice", "speed") if s.get(k)}}
    if s.get("visual"):
        out["visual"] = styles.or_default(s["visual"])
    if s.get("format") in jobs.FORMATS:
        out["format"] = s["format"]
    if s.get("quality") in jobs.QUALITY:
        out["quality"] = s["quality"]
    if "captions" in s:
        out["captions"] = bool(s["captions"])
    if s.get("motion"):
        out["motion"], out["clips"] = clips.choice(s)
    if s.get("part_seconds"):
        out["part_seconds"] = _number(s, "part_seconds")
    if s.get("parts") == "auto":      # gleiche Gesamtlänge, aufgeteilt nach den gewählten Sekunden
        out["parts"] = min(LIMITS["parts"][1], max(1, round(p["parts"] * p["part_seconds"] / out["part_seconds"])))
    elif s.get("parts"):
        out["parts"] = _number(s, "parts")
    return out


def order(base, cfg, make):
    """{preset, topic, language, settings} -> Felder eines Auftrags, der seine Story erst beim Start schreibt (Aufruf von job)."""
    p = adjust(get(base, make.get("preset")), make.get("settings"))
    if p["profile"] not in cfg["profiles"]:
        raise RuntimeError(f"Das Profil „{p['profile']}“ aus dem Preset gibt es nicht mehr.")
    make = {"preset": p["id"], "topic": str(make.get("topic") or "").strip()[:300], "language": str(make.get("language") or ""),
            "settings": make.get("settings") or {}}
    return {"make": make, "title": p["name"] + (f": {make['topic']}" if make["topic"] else ""), "body": "",
            "profile": p["profile"], "part_seconds": p["part_seconds"]}


def job(base, cfg, preset_id, *, language=None, topic="", settings=None, log=print, task=None):
    """Schreibt eine neue Story und liefert die Felder für POST /api/render. Braucht das Sprachmodell (Grafikkarte)."""
    p = adjust(get(base, preset_id), settings)
    if p["profile"] not in cfg["profiles"]:
        raise RuntimeError(f"Das Profil „{p['profile']}“ aus dem Preset gibt es nicht mehr.")
    lang = language if language in langs.LANGS else p["lang"]
    topic = str(topic or "").strip() or pick_topic(base, p)
    prof = cfg["profiles"][p["profile"]]
    voice, speed = p["voice"], p["speed"]
    if voice not in langs.VOICES or lang not in langs.VOICES[voice]["langs"]:
        voice = speed = ""         # die gemerkte Stimme spricht diese Sprache nicht: Stimme des Profils
    if not voice:
        v = langs.default_voice(prof, lang, cfg["global"]["models_dir"], p["visual"])
        voice, speed = v["voice"], speed or v.get("speed", 1.0)
    task = task or storygen.NullJob()
    llm.require(lambda: task.step(llm.start_label()), task.cancelled)
    log(f"    Preset „{p['name']}“, Thema: {topic or 'frei erfunden'}")
    title, body = storygen.write_story(_prompt(p, topic), p["part_seconds"] * p["parts"], p["parts"], lang, prof.get("display_name", ""),
                                       job=task, speed=float(speed), voice=voice, kind=p["kind"], shape=p["shape"])
    _remember(base, p, topic)
    sub = (p["subreddit"].split("/") * 2)[lang == "de"] if p["subreddit"] else ""
    return {"story": title + "\n" + body, "language": lang, "source": {"kind": "preset", "subreddit": sub, "fiction": p["kind"] != "whatif"},
            "profile": p["profile"], "visual": p["visual"], "format": p["format"], "quality": p["quality"], "parts": str(p["parts"]),
            "part_seconds": p["part_seconds"], "captions": p["captions"], "motion": p["motion"], "clips": p["clips"], "voice": voice, "speed": speed,
            "preset": p["id"], "topic": topic}


def handle(path, data, base, cfg):
    """-> Antwort als dict oder None, wenn der Pfad nicht hierher gehört."""
    if path == "/api/presets/save":
        return save(base, cfg, data)
    if path == "/api/presets/delete":
        delete(base, data.get("id"))
        return {"ok": True}
    if path == "/api/presets/topic":
        return {"topic": pick_topic(base, get(base, data.get("id")))}
    return None
