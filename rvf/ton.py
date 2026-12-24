"""Schreibregeln für die Storys: was gute Kurzvideos gemeinsam haben.

Einstieg mitten im Ärger, jede Wendung folgt aus der vorigen („aber“, „also“ statt „und dann“), ein Erzähler mit Haltung,
genaue Details und kurze Pointen nach längeren Sätzen. Vor der Pointe macht die Stimme eine Pause (rvf/vortrag.py)."""
import re

STYLE = ("You write first-person stories in the style of popular Reddit story posts, to be performed aloud by a narrator in a "
         "short video. Viewers swipe away as soon as a sentence is boring or hard to follow.\n"
         "Opening: the first sentence is already in the middle of the trouble or makes a claim that nobody can leave alone. Never "
         "open with weather, time of day or a job description. By the third sentence it is clear who is who and what they want.\n"
         "Plot: everything is caused by what happened just before ('but', 'so'), never 'and then'. The luck of the narrator flips "
         "several times. The end surprises, but a detail mentioned earlier has prepared it. People could really act like this: "
         "they always have a reason, and the listener understands every step at first hearing.\n"
         "Narrator: a real person with an attitude who comments on what happens, not a reporter. Concrete, exact details (a "
         "number, an object, what somebody is holding) instead of general words. People speak in short direct quotes. Keep one tense.\n"
         "Rhythm: spoken language. After one or two longer sentences comes a very short one of 2 to 5 words that lands the point. "
         "The strongest word stands at the end of the sentence. A new paragraph before every turn.\n"
         "Ending: the last lines show the result of the surprise, so that nobody asks what happened. Then a short last line that "
         "lands. No moral, no summary of feelings.\n"
         "Forbidden: stock phrases such as 'my heart was racing', 'I could not believe my eyes', 'little did I know' and their "
         "translations, and calling something funny, absurd, crazy or madness.\n"
         "No markdown, no headings, no hashtags, no emojis, no comments about your work. In German: natural everyday German as "
         "people really speak it, correct grammar (articles, gender, cases), never word-for-word English phrasing.\n")
HUMOR = ("Humour: at least every third sentence makes people smile. Only ONE thing in the story is odd, everything else is ordinary "
         "life that reacts to it with perfect logic. The narrator stays serious. Use understatement, exact details, answers that "
         "miss the point, small self-mockery, and one thing that comes back changed in the last line. No puns, no poetic or "
         "invented words, no random nonsense, and never explain a joke.\n"
         "Endings that work: somebody gets exactly what they demanded, and that is the punishment; the clever solution of the "
         "narrator becomes the next problem; the last person you would expect takes it completely seriously. No hidden secret, "
         "nothing turns out to be something else.\n")
SERIOUS = ("Mood: suspense and real feeling. Tension comes from small, exact details that are slightly wrong, each one worse than the "
           "last. The narrator tries to explain them away with common sense, and that stops working. At most one dry remark early "
           "on, no jokes after that. Say what is seen and heard, never that it is scary.\n"
           "Endings that work: a harmless detail from the beginning suddenly means something; the explanation that calmed "
           "everybody down turns out to be impossible; the narrator understands one thing a moment too late.\n")

# Ein ganzes Beispiel zeigt einem kleinen Modell mehr als jede Regel. Alle sind selbst geschrieben.
FUNNY_DE = """Mein Nachbar hat meinen Gartenzwerg angezeigt. Nicht mich. Den Zwerg.

Angeblich starrt er ihm beim Grillen auf die Wurst. Ich bin ein friedlicher Mensch, also habe ich den Zwerg umgedreht. Das war ein Fehler.

Denn jetzt schaute er zu Frau Pohl. Frau Pohl ist zweiundachtzig und besitzt einen Laubbläser. Um sechs Uhr morgens stand sie damit an meinem Zaun. „Der guckt“, sagte sie.

Also habe ich ihm eine Sonnenbrille aufgesetzt. Damit waren alle zufrieden. Zwei Tage lang.

Dann stand ein Mann vom Ordnungsamt vor der Tür, mit Klemmbrett. Er ging einmal um den Zwerg herum, schrieb sehr lange etwas auf und fragte, wo man so einen kaufen kann.

Heute stehen in unserer Straße elf Zwerge, alle mit Sonnenbrille. Nur mein Nachbar hat keinen. Der grillt jetzt drinnen."""
FUNNY_EN = """My neighbour reported my garden gnome. Not me. The gnome.

Apparently it stares at his sausages when he has a barbecue. I am a peaceful person, so I turned the gnome around. That was a mistake.

Because now it was facing Mrs Pohl. Mrs Pohl is eighty-two and owns a leaf blower. At six in the morning she stood at my fence with it. "He's looking," she said.

So I gave him sunglasses. Everybody was happy. For two days.

Then a man from the council was at my door, with a clipboard. He walked around the gnome once, wrote something down for a very long time and asked where you can buy one.

Today there are eleven gnomes on our street, all wearing sunglasses. Only my neighbour doesn't have one. He barbecues indoors now."""
SERIOUS_DE = """Meine Tochter winkt jeden Abend aus dem Fenster. Süß, dachte ich. Wir wohnen im vierten Stock, und gegenüber ist nur eine Mauer.

Am Montag habe ich gefragt, wem sie winkt. „Dem Mann“, sagte sie. Kinder haben Fantasie. Ich habe die Vorhänge zugezogen und nicht mehr daran gedacht.

Am Mittwoch waren sie wieder offen. Meine Tochter kommt nicht an die Vorhänge. Sie ist vier.

Also habe ich mich abends selbst ans Fenster gestellt. Nur die Mauer, nur mein Spiegelbild. Ich habe gewinkt, um ihr zu zeigen, dass da niemand ist.

Sie hat gelacht. „Siehst du, Papa?“, sagte sie. „Er fängt immer vor dir an.“"""
SERIOUS_EN = """My daughter waves out of the window every night. Cute, I thought. We live on the fourth floor, and there is nothing across from us but a wall.

On Monday I asked who she was waving to. "The man," she said. Children have imagination. I closed the curtains and forgot about it.

On Wednesday they were open again. My daughter can't reach the curtains. She is four.

So that night I stood at the window myself. Just the wall, just my reflection. I waved, to show her that nobody was there.

She laughed. "See, Daddy?" she said. "He always starts before you do." """.strip()

_SERIOUS = re.compile(r"grusel|horror|unheimlich|creepy|scary|spooky|eerie|letsnotmeet|nosleep|glitch_in_the_matrix|thetruthishere|"
                      r"(?-i:\b(?:ernst|ernste[nrsm]?|Ernste[nrs]?)\b)|\bserious|traurig|\bsad\b|tragisch|tragic|\brührend|emotional|"
                      r"ohne (?:humor|witz)|nicht (?:lustig|witzig)|not funny", re.I)
_FUNNY = re.compile(r"(?<!nicht )(?:lustig|witzig)|(?<!ohne )humor|(?<!not )\bfunny|comedy|komisch", re.I)


def reddit(wish="", language="en"):
    """Regeln passend zum Wunsch: Humor ist Standard, bei Grusel und ernsten Themen stattdessen Spannung."""
    funny = bool(_FUNNY.search(wish)) or not _SERIOUS.search(wish)
    if language == "de":
        example = FUNNY_DE if funny else SERIOUS_DE
    else:
        example = FUNNY_EN if funny else SERIOUS_EN
    return (STYLE + (HUMOR if funny else SERIOUS) + "This is the tone and the rhythm (another topic, never reuse its sentences, "
            f"names, objects or jokes):\n<example>\n{example}\n</example>")
