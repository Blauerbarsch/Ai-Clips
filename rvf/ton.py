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

# „Was wäre, wenn du …“: ein Erzähler spricht die Zuschauer an, die Figuren im Bild reden nicht.
WHATIF = ("You write funny explainer stories of the kind 'What if you had to ...', performed aloud by one cheeky narrator in a short "
          "video. Viewers swipe away as soon as a sentence is boring, sounds like a textbook or is hard to follow.\n"
          "Form: present tense, addressing the viewer as 'you' (German: informal 'du', never 'Sie'), never 'I'. The title is the "
          "what-if question itself (German: \"Was wäre, wenn du ...?\"). The first sentence does not repeat it, it already names the "
          "first problem.\n"
          "Plot: everything is caused by what happened just before ('but', 'so'). You try to do something simple with what there is, "
          "it goes wrong for a reason, and the solution causes the next problem. One or two local people with a name or a job watch, "
          "misunderstand and react with perfect logic of their own.\n"
          "Humour: cheeky and dry, at the expense of the viewer and the locals. Exact details, understatement, reactions that miss the "
          "point, and one small detail that comes back changed in the last line. Never explain a joke, no puns, no random nonsense.\n"
          "An episode stops right when somebody does something with the thing that nobody planned.\n"
          "Rhythm: spoken language. Two or three flowing sentences of 8 to 18 words, linked by 'but', 'so' or 'because', then one very "
          "short one that lands the joke. Never begin two sentences in a row with the same word, and "
          "begin only every fourth sentence with 'you' or 'du'. A new paragraph before every turn.\n"
          "Facts: every technical, historical and scientific fact must be true. If you are not sure, leave it out. Never invent "
          "numbers about history or science. Objects do not vibrate, glow or move by themselves.\n"
          "Ending: the attempt works, but only half, and somebody pays for it in a harmless way. The last line is a punchline. No moral, "
          "no lesson, no praise for science or friendship, no question to the viewers.\n"
          "Never an adventure: no storms, shipwrecks, fires, fights or deaths. Trouble is small, exact and embarrassing. No markdown, no headings, no hashtags, no emojis, no comments about your work. In German: "
          "natural everyday German as people really speak it, correct grammar, never word-for-word English phrasing.\n")
WHATIF_DE = """Im Dorf gibt es alles für deine Pizza. Außer Tomaten. Die wachsen gerade in Amerika, und von Amerika hat hier noch niemand gehört.

Also Pizza ohne Tomaten. Das Mehl ist braun und grob, und ein bisschen Mühlstein ist auch drin. Gut für die Zähne, sagt der Müller. Er hat noch vier.

Fehlt nur die Hefe. Kennt keiner. Aber auf dem Bier schwimmt Schaum, und der bringt Teig zum Aufgehen. Du fragst den Brauer, ob du den Schaum haben kannst. Nur den Schaum. Da holt er seine Frau, damit sie das auch hört.

Der Teig geht auf, der Käse kommt drauf, und das ganze Dorf steht vor dem Ofen. Leider hat der Ofen keinen Schalter. Eine Hälfte ist schwarz.

Die andere Hälfte probiert der Müller. Er kaut sehr lange, nickt und spuckt etwas in seine Hand.

Jetzt hat er noch drei."""
WHATIF_EN = """The village has everything you need for a pizza. Except tomatoes. Those are growing in America right now, and nobody here has heard of America.

So, pizza without tomatoes. The flour is brown and coarse, with a bit of millstone in it. Good for your teeth, says the miller. He has four left.

Only the yeast is missing. Never heard of it. But there is foam on the beer, and foam makes dough rise. You ask the brewer if you can have the foam. Just the foam. He goes and gets his wife, so that she can hear this too.

The dough rises, the cheese goes on top, and the whole village is standing around the oven. Sadly, the oven has no switch. One half is black.

The miller tries the other half. He chews for a very long time, nods and spits something into his hand.

Now he has three."""

# „In dieser Stadt“: eine einzige verrückte Regel, die alle ernst nehmen. Vorbild ist nur der Aufbau des Trends, alle Texte sind eigene.
STADT = ("You write very short, funny stories of the kind 'In this town, everybody ...', performed aloud by a narrator in a cartoon video. "
         "Viewers swipe away as soon as a sentence is boring or hard to follow.\n"
         "Form: first person. The narrator lives in the town and is the only one who does not fit in. The title is the rule of the town and "
         "begins with \"In this town\" (German: \"In dieser Stadt\"), at most 9 words. The first sentence does not repeat it, it shows how "
         "far the rule goes in everyday life.\n"
         "Plot, in this order: how everybody follows the rule, with three exact examples, each one more absurd; why the narrator is "
         "different, in one short sentence; how the town reacts to that, very politely and with perfect logic; something big happens and "
         "the rule makes it worse; exactly the thing that is wrong with the narrator helps; a twist that changes the rule.\n"
         "Only ONE thing is odd: the rule. Everything else is ordinary life that takes it completely seriously. If a giant animal is "
         "mentioned, call it by its full name (German: Riesenente, English: giant duck) and say clearly when it sleeps and when it wakes up.\n"
         "Every sentence is something you can see in a picture: people, things, places in the town. No thoughts, no explanations.\n"
         "Rhythm: spoken language, 5 to 16 words per sentence. After two longer sentences comes a very short one that lands the joke.\n"
         "Ending: the last line is a punchline in which a detail from the beginning comes back changed. No moral, no lesson.\n"
         "Harmless: nobody gets hurt or dies. No brands, no names of games. No markdown, no headings, no hashtags, no emojis, no comments about your "
         "work. In German: natural everyday German as people really speak it, correct grammar, never word-for-word English phrasing.\n")
STADT_DE = """In dieser Stadt laufen alle rückwärts

Keiner sieht, wohin er geht, aber alle wissen ganz genau, wo sie waren. Das wichtigste Wort hier ist Entschuldigung.

Ich laufe vorwärts. Das finden die Leute unheimlich. „Du starrst die Zukunft an“, sagte mein Nachbar. Sehr freundlich, zu meinem Hinterkopf.

Dann war am Freitag ein Loch in der Hauptstraße. Und am Freitag war natürlich auch der große Umzug. Zweihundert Leute mit Trompeten marschierten auf das Loch zu, alle rückwärts.

Also rannte ich nach vorn und breitete die Arme aus. Sie stießen gegen mich, einer nach dem anderen. Alle zweihundert.

Dafür gab es einen Orden. Die Bürgermeisterin hat ihn mir auf den Rücken gesteckt. Da sehen ihn alle."""
STADT_EN = """In this town, everybody walks backwards

Nobody sees where they are going, but everybody knows exactly where they have been. The most important word here is sorry.

I walk forwards. People find that creepy. "You are staring at the future," my neighbour said. Very politely, to the back of my head.

Then on Friday there was a hole in the main street. And of course on Friday there was also the big parade. Two hundred people with trumpets marched towards the hole, all of them backwards.

So I ran to the front and spread my arms. They bumped into me one after another. All two hundred.

I got a medal for it. The mayor pinned it to my back. That's where everybody can see it."""

_SERIOUS = re.compile(r"grusel|horror|unheimlich|creepy|scary|spooky|eerie|letsnotmeet|nosleep|glitch_in_the_matrix|thetruthishere|"
                      r"(?-i:\b(?:ernst|ernste[nrsm]?|Ernste[nrs]?)\b)|\bserious|traurig|\bsad\b|tragisch|tragic|\brührend|emotional|"
                      r"ohne (?:humor|witz)|nicht (?:lustig|witzig)|not funny", re.I)
_FUNNY = re.compile(r"(?<!nicht )(?:lustig|witzig)|(?<!ohne )humor|(?<!not )\bfunny|comedy|komisch", re.I)


def _with_example(rules, example):
    return (f"{rules}This is the tone and the rhythm (another topic, never reuse its sentences, names, objects or jokes):\n"
            f"<example>\n{example}\n</example>")


def whatif(language="en"):
    return _with_example(WHATIF, WHATIF_DE if language == "de" else WHATIF_EN)


def stadt(language="en"):
    return _with_example(STADT, STADT_DE if language == "de" else STADT_EN)


def reddit(wish="", language="en"):
    """Regeln passend zum Wunsch: Humor ist Standard, bei Grusel und ernsten Themen stattdessen Spannung."""
    funny = bool(_FUNNY.search(wish)) or not _SERIOUS.search(wish)
    if language == "de":
        example = FUNNY_DE if funny else SERIOUS_DE
    else:
        example = FUNNY_EN if funny else SERIOUS_EN
    return _with_example(STYLE + (HUMOR if funny else SERIOUS), example)
