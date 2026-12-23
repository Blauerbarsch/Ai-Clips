"""Baut library/stories.json: eigene Beispiel-Storys im Reddit-Stil (frei erfunden, keine echten Beiträge)
samt fertigem 2D-Comic-Szenenplan, damit sie auch ohne API-Schlüssel gut aussehen.
Zeile: (Satz, wer, Gesicht, Comic-Wort, Gegenstand, Ort, Effekt[, Sprechblase])
wer: me | them | both | x (dritte Person) ; Ort: none/kitchen/office/meeting/door:XX/home/outside/party"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from rvf import textproc  # noqa: E402

ANIM = {"SmileLol": "laugh", "Rage": "shake", "VeryAngry": "shake", "Angry": "shake", "Hectic": "sob",
        "ConcernedFear": "shake", "Fear": "shake", "SmileBig": "jump", "Cheeky": "idle", "LoveGrin": "jump"}
SFX = {"SmileLol": "boing", "Rage": "boom", "VeryAngry": "boom", "Hectic": "wahwah", "ConcernedFear": "scratch",
       "Fear": "scratch", "Awe": "scratch", "SmileBig": "tada", "Cheeky": "ding", "Suspicious": "boing"}
BGS = ["blue", "yellow", "green", "pink", "purple", "teal", "orange", "red"]
FULL = ["ShirtPantsWB", "CrossedArmsWB", "PointingFingerWB", "WalkingWB", "BlazerPantsWB"]
CLOSE = ["Shirt", "Hoodie", "Coffee", "Device", "Explaining", "PointingUp", "ArmsCrossed", "Sweater"]


def scene(i, line, night):
    text, who, face, word, item, setting, fx, *rest = line
    bubble = rest[0] if rest else ""
    label = ""
    if setting.startswith("door:"):
        setting, label = "door", setting[5:]
    anim = ANIM.get(face, "idle")
    actors = []
    if who == "both":
        actors = [{"id": "me", "x": -0.8, "size": "full", "body": FULL[i % 5], "face": "Calm", "face2": "Suspicious",
                   "anim": "idle", "anim2": "none", "talk": True, "flip": False, "enter": "none"},
                  {"id": "them", "x": 0.8, "size": "full", "body": FULL[(i + 2) % 5], "face": "Calm", "face2": face,
                   "anim": "idle", "anim2": anim, "talk": False, "flip": True, "enter": "right" if i % 4 == 1 else "none"}]
        main = "them"
    elif item != "none":
        actors = [{"id": who, "x": -0.75, "size": "full", "body": FULL[i % 5], "face": "Calm", "face2": face,
                   "anim": "idle", "anim2": anim, "talk": who == "me", "flip": False,
                   "enter": "left" if i % 3 == 1 else "none"}]
        main = who
    else:
        actors = [{"id": who, "x": 0, "size": "close", "body": CLOSE[i % 8], "face": "Calm" if face != "Calm" else "Smile",
                   "face2": face, "anim": "idle", "anim2": anim, "talk": who == "me", "flip": False, "enter": "none"}]
        main = who
    bg = "night" if night and i % 2 == 0 else BGS[i % 8]
    return {"first_sentence": i, "last_sentence": i, "bg": bg, "burst": bool(word) and not night,
            "setting": setting, "setting_label": label, "actors": actors, "word": word, "item": item,
            "item_label": "", "item_x": 0.55, "bubble_actor": main if bubble else "", "bubble": bubble,
            "particles": fx, "particles_actor": main, "punch": bool(word), "beat": 0.55,
            "beat_sfx": SFX.get(face, "pop") if word else "none"}


def story(profile, sub, title, cast, lines, hot, night=False):
    body = " ".join(l[0] for l in lines[1:])
    n = len(textproc.sentences(textproc.clean(body, True)))
    assert n == len(lines) - 1, (title, n, len(lines) - 1)
    return {"profile": profile, "subreddit": sub, "title": title, "body": body,
            "plan": {"cast": cast, "hot_words": hot, "scenes": [scene(i, l, night) for i, l in enumerate(lines)]}}


C = lambda hair, color, **k: {"hair": hair, "color": color, **k}  # noqa: E731
S = []

# ---------------------------------------------------------------- hfy
S.append(story("hfy", "HFY", "The aliens banned humans from the galactic cooking contest",
    {"me": C("ShortMessy", "#ffd54f"), "them": C("Bald", "#b39ddb", accessory="GlassRoundThick")}, [
    ("The aliens banned humans from the galactic cooking contest", "them", "Serious", "BANNED!", "none", "none", "none"),
    ("Every year the Galactic Council holds a cooking contest, and every year a human wins.", "me", "SmileBig", "WINNER!", "trophy", "party", "confetti"),
    ("The judges finally asked why our food tastes so intense.", "them", "Suspicious", "HMM...", "none", "meeting", "none"),
    ("Our chef calmly explained that humans eat plants that evolved to poison us.", "me", "Cheeky", "", "chili", "none", "none"),
    ("The room went completely silent.", "them", "Awe", "...", "none", "meeting", "none"),
    ("Then he added that we grow them on purpose, because the pain is fun.", "me", "SmileLol", "HA HA!", "none", "none", "none"),
    ("Three judges fainted on the spot.", "them", "ConcernedFear", "THUD!", "none", "none", "sweat"),
    ("The fourth judge tasted one ghost pepper and cried for an hour.", "them", "Hectic", "WAAAH!", "chili", "none", "tears"),
    ("Humans are now officially classified as a spicy hazard.", "them", "Serious", "DANGER!", "skull", "door:LAW", "none"),
    ("We printed it on t-shirts.", "me", "SmileBig", "YES!", "gift", "party", "confetti"),
], ["galactic", "human", "poison", "silent", "fainted", "pepper", "cried", "hazard"], night=True))

S.append(story("hfy", "HFY", "The alien crew learned why humans name their spaceships",
    {"me": C("Bun", "#ffd54f"), "them": C("Mohawk", "#69f0ae")}, [
    ("The alien crew learned why humans name their spaceships", "them", "Awe", "WHY?!", "none", "none", "none"),
    ("My alien shipmate found me patting the wall of our engine room and whispering to it.", "both", "Suspicious", "PAT PAT", "none", "none", "none", "Good girl, Betsy"),
    ("He asked if the ship was alive.", "them", "Concerned", "ALIVE?", "none", "none", "none"),
    ("I told him no, but she gets grumpy when you ignore her.", "me", "Cheeky", "", "none", "none", "none"),
    ("He laughed and called me a primitive.", "them", "SmileLol", "HA HA!", "none", "none", "none"),
    ("Two days later, every system failed except ours.", "them", "ConcernedFear", "BOOM!", "bomb", "none", "steam"),
    ("Betsy kept the lights on through the whole meteor storm.", "me", "SmileBig", "", "key", "none", "none"),
    ("Now my shipmate brings her a snack every morning.", "them", "LoveGrin", "AWW!", "cake", "none", "none"),
    ("He swears it helps.", "them", "Smile", "", "none", "none", "none", "It works!"),
], ["spaceships", "alive", "grumpy", "primitive", "failed", "betsy", "snack"], night=True))

S.append(story("hfy", "HFY", "Humans are the only species that pets dangerous animals",
    {"me": C("Afro", "#ffd54f"), "them": C("BaldSides", "#80deea", facialHair="Goatee")}, [
    ("Humans are the only species that pets dangerous animals", "them", "Awe", "WHAT?!", "none", "none", "none"),
    ("Our new alien ambassador visited a human zoo for the first time.", "them", "Smile", "", "none", "outside", "none"),
    ("She watched a little girl hug a giant dog that could eat her in one bite.", "them", "ConcernedFear", "EEK!", "heart", "outside", "sweat"),
    ("The girl just giggled and kissed it on the nose.", "me", "SmileBig", "SMOOCH!", "none", "none", "none"),
    ("The ambassador wrote a very panicked report to her home planet.", "them", "Hectic", "PANIC!", "letter", "office", "sweat"),
    ("Her report said that humans befriend predators for fun.", "them", "Fear", "", "letter", "none", "none"),
    ("The reply came back the next day.", "them", "Suspicious", "BEEP!", "phone", "none", "none"),
    ("It said: do not, under any circumstances, make them angry.", "them", "Serious", "NOPE!", "skull", "none", "none"),
], ["pets", "dangerous", "hug", "panicked", "predators", "angry"], night=True))

# ---------------------------------------------------------------- revenge
S.append(story("revenge", "pettyrevenge", "My coworker kept stealing my lunch, so I made it extremely spicy",
    {"me": C("Long", "#ffd54f"), "them": C("ShortMessy", "#69f0ae", facialHair="Goatee"), "x": C("Bun", "#ff8a80", accessory="GlassButterfly")}, [
    ("My coworker kept stealing my lunch, so I made it extremely spicy", "them", "Cheeky", "YOINK!", "lunchbox", "kitchen", "none"),
    ("Every single day my lunch vanished from the office fridge.", "me", "Angry", "GONE!", "none", "kitchen", "steam"),
    ("So I labeled it: extremely spicy, do not eat.", "me", "Cheeky", "SLAP!", "lunchbox", "none", "none"),
    ("He laughed and ate it anyway.", "them", "SmileLol", "NOM NOM", "food", "none", "crumbs"),
    ("It was ghost pepper curry.", "them", "Awe", "GHOST!", "chili", "none", "none"),
    ("He cried through the entire meeting.", "them", "Hectic", "WAAAH!", "none", "meeting", "tears"),
    ("HR told me I can't weaponize food.", "x", "Serious", "NOPE!", "none", "door:HR", "none", "No food weapons!"),
    ("Now he brings his own lunch.", "them", "Tired", "", "lunchbox", "none", "none"),
    ("Worth it.", "me", "SmileBig", "WORTH IT!", "none", "party", "confetti"),
], ["lunch", "spicy", "stealing", "ghost", "pepper", "cried", "hr", "worth"]))

S.append(story("revenge", "pettyrevenge", "My neighbor kept parking in my spot, so I got creative",
    {"me": C("MediumShort", "#ffd54f"), "them": C("Afro", "#69f0ae")}, [
    ("My neighbor kept parking in my spot, so I got creative", "them", "Cheeky", "MINE!", "car", "outside", "none"),
    ("For three weeks my neighbor parked his giant truck in my reserved spot.", "them", "Smile", "VROOM!", "car", "outside", "none"),
    ("I left polite notes on his windshield.", "me", "Calm", "", "letter", "outside", "none"),
    ("He crumpled them up and threw them on the ground.", "them", "Contempt", "PFFT!", "none", "none", "none"),
    ("So I called the landlord, who confirmed the spot was officially mine.", "me", "Cheeky", "RING!", "phone", "home", "none"),
    ("The next morning a tow truck showed up at six AM.", "me", "SmileBig", "BEEP BEEP", "car", "outside", "none"),
    ("My neighbor ran outside in his pajamas, screaming at the driver.", "them", "Rage", "NOOO!", "none", "outside", "steam"),
    ("Now he parks three blocks away and waves at me every morning.", "both", "Tired", "", "none", "outside", "none", "Morning..."),
], ["parking", "truck", "notes", "landlord", "tow", "pajamas", "screaming"]))

S.append(story("revenge", "MaliciousCompliance", "My boss said to print every email, so I did",
    {"me": C("ShortCurly", "#ffd54f"), "them": C("BaldSides", "#b39ddb", accessory="GlassRoundThick", facialHair="MoustacheThin")}, [
    ("My boss said to print every email, so I did", "them", "Serious", "PRINT!", "letter", "office", "none"),
    ("My boss does not trust computers.", "them", "Suspicious", "HMM...", "laptop", "office", "none"),
    ("He told me to print every single email I receive and put it on his desk.", "them", "Driven", "", "letter", "office", "none", "Every. Single. One."),
    ("I get about four hundred emails a day.", "me", "Awe", "400?!", "laptop", "none", "none"),
    ("By Friday his office looked like a paper snowstorm.", "them", "ConcernedFear", "FWOOSH!", "letter", "office", "sweat"),
    ("He couldn't find his chair, his phone, or his coffee.", "them", "Hectic", "WHERE?!", "coffee", "none", "sweat"),
    ("On Monday he told me to stop printing.", "them", "Tired", "STOP!", "none", "office", "none"),
    ("I asked him to send that instruction by email.", "me", "Cheeky", "DING!", "laptop", "none", "none"),
    ("I printed it.", "me", "SmileBig", "PRINT!", "letter", "party", "confetti"),
], ["print", "email", "four", "hundred", "snowstorm", "stop", "printed"]))

# ---------------------------------------------------------------- drama (AITA)
S.append(story("drama", "AmItheAsshole", "AITA for eating the last slice of my own birthday cake?",
    {"me": C("LongCurly", "#ffd54f"), "them": C("MediumStraight", "#ff8a80")}, [
    ("AITA for eating the last slice of my own birthday cake?", "me", "Concerned", "AITA?", "cake", "party", "none"),
    ("I baked my own birthday cake because nobody else offered.", "me", "Tired", "", "cake", "kitchen", "none"),
    ("My sister invited fifteen friends I had never met.", "them", "SmileBig", "SURPRISE!", "none", "party", "confetti"),
    ("They ate everything in twenty minutes.", "them", "EatingHappy", "NOM NOM", "food", "party", "crumbs"),
    ("I hid the very last slice in the fridge for myself.", "me", "Cheeky", "SNEAKY!", "cake", "kitchen", "none"),
    ("My sister found me eating it and called me selfish.", "both", "Angry", "SELFISH!", "cake", "kitchen", "steam", "Selfish!"),
    ("Apparently her friend wanted to take it home.", "them", "Contempt", "", "none", "none", "none"),
    ("It was my birthday.", "me", "Serious", "MY DAY!", "cake", "none", "none"),
    ("So, am I the jerk here?", "me", "Concerned", "NTA?", "none", "none", "none"),
], ["birthday", "cake", "fifteen", "everything", "slice", "selfish", "jerk"]))

S.append(story("drama", "AmItheAsshole", "AITA for not giving my roommate my Wi-Fi password?",
    {"me": C("Short", "#ffd54f", accessory="GlassRoundThick"), "them": C("Bangs", "#f48fb1")}, [
    ("AITA for not giving my roommate my Wi-Fi password?", "me", "Concerned", "AITA?", "laptop", "home", "none"),
    ("My roommate refused to pay for internet because she says she uses her phone data.", "them", "Contempt", "NOPE!", "phone", "home", "none"),
    ("Fine, so I pay for it alone.", "me", "Tired", "", "money", "none", "none"),
    ("Last week her phone data ran out.", "them", "Awe", "0 GB!", "phone", "none", "none"),
    ("Now she wants my password every single night.", "them", "Cute", "PLEASE?", "none", "home", "none", "Pretty please?"),
    ("I told her she can share the bill and get the password.", "me", "Cheeky", "DEAL?", "money", "none", "none"),
    ("She told everyone I'm a greedy landlord.", "them", "Rage", "GREEDY!", "none", "none", "steam"),
    ("Half our friends agree with her.", "them", "Suspicious", "", "phone", "none", "none"),
    ("Am I the jerk?", "me", "Concerned", "NTA?", "laptop", "none", "none"),
], ["wi-fi", "password", "internet", "data", "bill", "greedy", "jerk"]))

S.append(story("drama", "AmItheAsshole", "AITA for wearing the same dress as the bride?",
    {"me": C("LongBangs", "#ffd54f"), "them": C("BunCurly", "#fff"), "x": C("GrayMedium", "#b39ddb")}, [
    ("AITA for wearing the same dress as the bride?", "me", "ConcernedFear", "OOPS!", "ring", "party", "none"),
    ("I bought a white dress on sale for my cousin's wedding.", "me", "SmileBig", "SALE!", "money", "none", "none"),
    ("I did not know it was a wedding dress.", "me", "Concerned", "", "none", "none", "none"),
    ("When I arrived, the bride was wearing the exact same one.", "both", "Awe", "GASP!", "none", "party", "none"),
    ("Everyone started taking photos of us side by side.", "them", "Hectic", "CLICK!", "phone", "party", "sweat"),
    ("The bride cried and her mom yelled at me in front of everyone.", "x", "Rage", "OUT!", "none", "party", "steam"),
    ("I left and changed into jeans in my car.", "me", "Tired", "", "car", "outside", "none"),
    ("Now the family group chat calls me the second bride.", "me", "Hectic", "BRIDE #2", "phone", "home", "tears"),
    ("Am I the jerk here?", "me", "Concerned", "AITA?", "none", "none", "none"),
], ["dress", "wedding", "bride", "photos", "cried", "yelled", "jerk"]))

# ---------------------------------------------------------------- creepy
S.append(story("creepy", "LetsNotMeet", "Someone kept leaving my doormat perfectly straight",
    {"me": C("Medium", "#ffd54f"), "them": C("Beanie", "#90caf9")}, [
    ("Someone kept leaving my doormat perfectly straight", "me", "Suspicious", "HMM...", "none", "door:", "none"),
    ("I live alone, and I never straighten my doormat.", "me", "Calm", "", "key", "home", "none"),
    ("For two weeks it was perfectly aligned every morning.", "me", "Concerned", "", "none", "door:", "none"),
    ("So I put a tiny camera above my door.", "me", "Driven", "CLICK!", "phone", "home", "none"),
    ("At three AM, a man walked up and kneeled down on my mat.", "them", "Blank", "...", "none", "door:", "none"),
    ("He fixed the corners very carefully, then pressed his ear to my door.", "them", "Serious", "SHHH", "none", "door:", "none"),
    ("He stayed there for forty minutes.", "them", "Blank", "", "none", "door:", "none"),
    ("The police said it was my upstairs neighbor.", "me", "ConcernedFear", "EEK!", "phone", "home", "sweat"),
    ("I moved out the same week.", "me", "Fear", "NOPE!", "key", "outside", "sweat"),
], ["doormat", "alone", "camera", "three", "man", "ear", "forty", "neighbor"], night=True))

S.append(story("creepy", "Glitch_in_the_Matrix", "My coffee order was ready before I ordered it",
    {"me": C("ShortWavy", "#ffd54f"), "them": C("Bun", "#80deea")}, [
    ("My coffee order was ready before I ordered it", "me", "Awe", "WHAT?!", "coffee", "none", "none"),
    ("I walked into a cafe I had never visited before.", "me", "Smile", "", "none", "outside", "none"),
    ("Before I said a word, the barista handed me a cup with my name on it.", "them", "Smile", "", "coffee", "kitchen", "none", "Here you go!"),
    ("It was my exact order, oat milk and extra caramel.", "me", "Awe", "HOW?!", "coffee", "none", "none"),
    ("She said I had ordered it ten minutes ago.", "them", "Calm", "10 MIN?", "none", "none", "none"),
    ("Ten minutes ago I was still at home.", "me", "ConcernedFear", "", "key", "home", "sweat"),
    ("She showed me the receipt, and it had my card number on it.", "them", "Serious", "BEEP!", "money", "none", "none"),
    ("I never went back to that cafe.", "me", "Fear", "NOPE!", "none", "outside", "sweat"),
    ("But last week, my phone showed one new photo of me drinking that coffee.", "me", "Hectic", "EEK!", "phone", "none", "sweat"),
], ["coffee", "name", "exact", "ten", "minutes", "receipt", "photo"], night=True))

S.append(story("creepy", "LetsNotMeet", "The hitchhiker knew where I lived",
    {"me": C("ShortVolumed", "#ffd54f"), "them": C("HatHip", "#b39ddb", facialHair="Full")}, [
    ("The hitchhiker knew where I lived", "them", "Blank", "...", "car", "outside", "none"),
    ("I picked up a hitchhiker on a rainy night, which I never do.", "me", "Calm", "", "car", "outside", "none"),
    ("He was very polite and barely said a word.", "them", "Calm", "", "none", "none", "none"),
    ("When we passed my street, he told me to turn left here.", "them", "Serious", "LEFT.", "car", "outside", "none", "Turn left here."),
    ("I had never told him where I lived.", "me", "ConcernedFear", "WAIT...", "none", "none", "sweat"),
    ("I kept driving straight and dropped him at a gas station.", "me", "Fear", "VROOM!", "car", "outside", "sweat"),
    ("He smiled and said he would see me at home.", "them", "Cheeky", "SEE YA", "none", "none", "none"),
    ("I slept at my sister's place for a week.", "me", "Hectic", "", "key", "home", "tears"),
], ["hitchhiker", "rainy", "polite", "left", "lived", "smiled", "home"], night=True))

# ---------------------------------------------------------------- worklife
S.append(story("worklife", "TalesFromTechSupport", "Have you tried turning it on?",
    {"me": C("ShortScratch", "#ffd54f", accessory="GlassRoundThick"), "them": C("GrayShort", "#ffab40")}, [
    ("Have you tried turning it on?", "me", "Tired", "BEEP?", "laptop", "office", "none"),
    ("A customer called our help line screaming that her brand new laptop was broken.", "them", "Rage", "BROKEN!", "phone", "office", "steam"),
    ("She said she had spent three hours trying to fix it.", "them", "Hectic", "3 HOURS!", "laptop", "none", "sweat"),
    ("I asked if the power light was on.", "me", "Calm", "", "phone", "office", "none", "Is the light on?"),
    ("She said, what power light?", "them", "Awe", "WHAT?", "none", "none", "none"),
    ("It had never been turned on.", "me", "Cheeky", "CLICK!", "laptop", "none", "none"),
    ("She pressed the button, and it started up instantly.", "them", "SmileBig", "TA-DA!", "laptop", "none", "confetti"),
    ("Then she asked for a discount for the emotional damage.", "them", "Cute", "DISCOUNT?", "money", "none", "none"),
    ("She got a free mouse pad.", "me", "SmileLol", "HA HA!", "gift", "office", "none"),
], ["laptop", "broken", "three", "hours", "power", "button", "discount"]))

S.append(story("worklife", "TalesFromRetail", "The customer who wanted to return a half eaten cake",
    {"me": C("Buns", "#ffd54f"), "them": C("LongAfro", "#f48fb1")}, [
    ("The customer who wanted to return a half eaten cake", "them", "Contempt", "REFUND!", "cake", "kitchen", "none"),
    ("A woman marched up to my register holding half a cake.", "them", "Driven", "STOMP!", "cake", "none", "none"),
    ("She said it did not taste good and wanted a full refund.", "them", "Angry", "YUCK!", "money", "none", "steam"),
    ("I pointed out that half of it was gone.", "me", "Suspicious", "HMM...", "cake", "none", "none"),
    ("She said she had to eat that much to be sure.", "them", "Cheeky", "", "none", "none", "none", "I had to be sure!"),
    ("My manager gave her the refund just to make her leave.", "me", "Tired", "SIGH...", "money", "office", "none"),
    ("The next week she came back with half a pizza.", "them", "SmileBig", "AGAIN?!", "food", "none", "none"),
    ("We now have a sign that says no refunds on eaten food.", "me", "SmileLol", "NOPE!", "none", "door:SIGN", "none"),
], ["cake", "refund", "half", "eat", "manager", "pizza", "sign"]))

S.append(story("worklife", "talesfromthefrontdesk", "The guest who wanted a room with a view of the ocean",
    {"me": C("Pomp", "#ffd54f"), "them": C("GrayBun", "#b39ddb", accessory="SunglassWayfarer")}, [
    ("The guest who wanted a room with a view of the ocean", "them", "Driven", "VIEW!", "key", "none", "none"),
    ("Our hotel is in the middle of a desert.", "me", "Tired", "", "none", "outside", "none"),
    ("A guest demanded a room with an ocean view.", "them", "Serious", "OCEAN!", "none", "door:DESK", "none", "Ocean view. Now."),
    ("I explained that the nearest ocean is six hundred miles away.", "me", "Calm", "600 MI", "none", "none", "none"),
    ("She said that was not her problem.", "them", "Contempt", "PFFT!", "none", "none", "none"),
    ("So I gave her the room facing the swimming pool.", "me", "Cheeky", "SPLASH!", "key", "none", "none"),
    ("She left a five star review about our beautiful ocean.", "them", "LoveGrin", "5 STARS!", "phone", "none", "confetti"),
], ["ocean", "view", "desert", "six", "hundred", "pool", "review"]))

# ---------------------------------------------------------------- tifu
S.append(story("tifu", "tifu", "TIFU by sending a voice message to my boss instead of my best friend",
    {"me": C("MediumBangs", "#ffd54f"), "them": C("BaldSides", "#b39ddb", accessory="GlassRoundThick")}, [
    ("TIFU by sending a voice message to my boss instead of my best friend", "me", "ConcernedFear", "OOPS!", "phone", "none", "sweat"),
    ("After a long meeting I recorded a two minute rant about how boring it was.", "me", "Rage", "BLAH BLAH", "phone", "meeting", "steam"),
    ("I imitated my boss's voice for most of it.", "me", "SmileLol", "HA HA!", "none", "none", "none"),
    ("Then I noticed the chat name at the top.", "me", "Awe", "WAIT...", "phone", "none", "none"),
    ("It was my boss.", "them", "Serious", "BOSS!", "none", "office", "none"),
    ("The message showed two blue check marks.", "me", "Hectic", "SEEN!", "phone", "none", "sweat"),
    ("He called me into his office ten minutes later.", "them", "Serious", "GULP!", "none", "door:BOSS", "none"),
    ("He said my impression was actually pretty good.", "them", "SmileBig", "", "none", "office", "none", "Not bad!"),
    ("Then he made me present the next meeting.", "me", "Tired", "OH NO", "laptop", "meeting", "tears"),
], ["voice", "boss", "rant", "imitated", "check", "office", "impression"]))

S.append(story("tifu", "tifu", "TIFU by microwaving fish in the office kitchen",
    {"me": C("ShortMessy", "#ffd54f"), "them": C("Long", "#80deea")}, [
    ("TIFU by microwaving fish in the office kitchen", "me", "Cheeky", "BEEP!", "food", "kitchen", "none"),
    ("I brought leftover fish for lunch and put it in the shared microwave.", "me", "Smile", "", "food", "kitchen", "none"),
    ("Within one minute the whole floor smelled like a harbor.", "them", "Awe", "STINK!", "none", "office", "steam"),
    ("People started opening windows in the middle of winter.", "them", "Hectic", "BRRR!", "none", "office", "none"),
    ("Someone pulled the fire alarm because they thought something was burning.", "them", "ConcernedFear", "RING RING!", "bomb", "none", "sweat"),
    ("Two hundred people stood outside in the snow because of my lunch.", "both", "Tired", "SNOW!", "none", "outside", "none"),
    ("My nickname at work is now Captain Fish.", "me", "SmileLol", "AHOY!", "trophy", "party", "confetti"),
], ["fish", "microwave", "smelled", "windows", "alarm", "snow", "captain"]))

S.append(story("tifu", "tifu", "TIFU by locking myself out on the balcony in a towel",
    {"me": C("CornRows", "#ffd54f"), "them": C("GrayShort", "#aed581")}, [
    ("TIFU by locking myself out on the balcony in a towel", "me", "Awe", "CLICK!", "key", "none", "none"),
    ("I stepped onto my balcony after a shower to check the weather.", "me", "Smile", "", "none", "outside", "none"),
    ("The door slid shut behind me and locked.", "me", "ConcernedFear", "CLACK!", "key", "door:", "sweat"),
    ("I was on the fourth floor wearing only a towel.", "me", "Hectic", "BRRR!", "none", "outside", "sweat"),
    ("My elderly neighbor saw me from her window and called the fire department.", "them", "SmileLol", "HA HA!", "phone", "home", "none"),
    ("A fire truck arrived with full sirens.", "them", "SmileBig", "WEE-OO!", "car", "outside", "none"),
    ("A crowd gathered and someone filmed the whole rescue.", "them", "Cheeky", "CLICK!", "phone", "outside", "none"),
    ("The video now has two million views.", "me", "Tired", "VIRAL!", "phone", "none", "confetti"),
], ["balcony", "towel", "locked", "fourth", "fire", "rescue", "million"]))

if __name__ == "__main__":
    out = os.path.join(HERE, "stories.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(S, f, indent=1, ensure_ascii=False)
    print(len(S), "Storys ->", out)
