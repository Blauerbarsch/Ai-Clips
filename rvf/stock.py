"""Fester Vorrat: Welches Wort im Szenenplan zeigt welches fertig gezeichnete Ding (cartoon/src/stock.tsx und furniture.tsx)?
So sind Nadel, Stein oder Schiff auch ohne Bild-Modell zu sehen. Entscheidend ist das Hauptwort: „bowl of water“ ist eine Schale,
„stone quarry“ ist kein Stein. Passt nichts genau, gibt es kein Bild, denn ein falsches Ding ist schlimmer als keins."""
import re

# Name: englische Wörter | deutsche Wörter (gelten auch am Ende: Eisennadel, Wasserschale)
WORDS = {
    "stone": "stone rock boulder ore pebble magnetite brick | stein steine felsen brocken erz", "crystal": "crystal sunstone gem gemstone diamond quartz jewel | sonnenstein kristall edelstein diamant quarz",
    "coal": "coal charcoal | kohle", "sand": "sand | sand", "straw": "straw hay haystack | stroh heu heuhaufen strohhaufen", "fire": "fire campfire bonfire flame | feuer lagerfeuer flamme",
    "log": "log trunk wood firewood branch stick | holz baumstamm ast", "plank": "plank board | brett bretter planke", "tree": "tree oak | baum", "flower": "flower rose | blume", "leaf": "leaf leave | blatt",
    "ice": "ice iceberg | eis eisblock", "bone": "bone | knochen", "feather": "feather quill | feder", "leather": "leather hide pelt fur | leder fell",
    "needle": "needle | nadel", "compass": "compass | kompass", "hammer": "hammer mallet | hammer", "pliers": "pliers tongs | zange", "axe": "axe ax hatchet | axt beil", "sword": "sword | schwert",
    "knife": "knife dagger | messer dolch", "saw": "saw | säge", "nail": "nail | nagel nägel", "anvil": "anvil | amboss", "bellows": "bellows | blasebalg", "oven": "oven furnace kiln forge stove | ofen schmelzofen",
    "rope": "rope | seil tau", "thread": "thread yarn string | faden garn", "ladder": "ladder | leiter", "magnet": "magnet lodestone | magnet magnetstein",
    "bowl": "bowl basin dish | schale schüssel", "cup": "glass tumbler | trinkglas wasserglas", "mug": "mug tankard beer mead ale | krug becher bier met", "jar": "jar vase urn | tontopf vase", "bottle": "bottle flask vial | flasche",
    "bucket": "bucket pail | eimer", "barrel": "barrel keg cask | fass", "pot": "pot cauldron kettle soup stew | topf kessel suppe", "basket": "basket | korb", "candle": "candle | kerze", "lamp": "lantern lamp | laterne lampe",
    "bulb": "bulb lightbulb | glühbirne", "chest": "chest treasure | truhe schatz", "box": "box crate carton | kiste karton", "table": "table workbench | tisch werkbank", "chair": "chair stool | stuhl", "mirror": "mirror | spiegel",
    "soap": "soap | seife", "cloth": "cloth fabric linen towel blanket | tuch stoff", "bread": "bread loaf | brot", "cheese": "cheese | käse", "meat": "meat steak ham | fleisch", "egg": "egg | ei eier", "apple": "apple | apfel", "potato": "potato potatoe | kartoffel",
    "seal": "seal | robbe seehund", "whale": "whale | wal", "fish": "fish herring cod salmon | fisch hering", "bird": "bird raven crow seagull gull pigeon | vogel rabe möwe", "chicken": "chicken hen rooster | huhn hahn", "cow": "cow ox bull | kuh ochse",
    "horse": "horse pony donkey | pferd esel", "dog": "dog puppy | hund", "cat": "cat kitten | katze", "sheep": "sheep lamb goat | schaf ziege", "pig": "pig boar | schwein", "rat": "rat mouse | ratte maus",
    "boat": "boat longship sailboat ship longboat warship canoe | boot schiff drachenboot langschiff", "bicycle": "bicycle bike | fahrrad", "wheel": "wheel | rad holzrad wagenrad", "cart": "cart wagon wheelbarrow | karren wagen",
    "rocket": "rocket missile | rakete", "gear": "gear cogwheel cog | zahnrad", "clock": "clock watch stopwatch | uhr", "glasses": "glasses spectacles eyeglasses | brille", "disc": "disc disk lens | linse glasscheibe quarzscheibe",
    "pipe": "pipe tube rod | rohr stange", "battery": "battery | batterie", "engine": "engine motor | motor", "book": "book diary notebook | buch tagebuch", "map": "map scroll parchment | karte landkarte pergament schriftrolle",
    "coin": "coin | münze münzen", "crown": "crown | krone", "shield": "shield | schild", "anchor": "anchor | anker", "sail": "sail | segel", "tent": "tent | zelt", "hut": "hut cabin cottage longhouse | hütte langhaus", "castle": "castle fortress | burg schloss",
    "hat": "hat | hut", "shoe": "shoe boot sandal | schuh stiefel", "umbrella": "umbrella | regenschirm", "camera": "camera | kamera", "door": "door gate | tür tor",
    # fertige Bausteine der Szenenpläne (furniture.tsx)
    "ship": "spaceship spacecraft starship | raumschiff", "helmet": "helmet | helm", "horn_helmet": "vikinghelmet | wikingerhelm hörnerhelm", "key": "key | schlüssel", "letter": "letter envelope | brief", "phone": "phone smartphone | handy telefon", "laptop": "laptop computer | computer", "money": "money cash banknote bill | geld geldschein",
    "cake": "cake | kuchen torte", "ring": "ring | ring", "trophy": "trophy | pokal", "car": "car | auto", "skull": "skull | schädel totenkopf", "gift": "gift present | geschenk", "coffee": "coffee | kaffee", "bomb": "bomb | bombe", "pizza": "pizza | pizza", "planet": "earth planet globe | erde planet", "chili": "chili pepper | chili",
}
TINTS = [("#8a5a35", r"mud|muddy|clay|schlamm|lehm"), ("#f2b632", r"gold|golden|goldene\w*"), ("#a8dff2", r"glass|ice|gläsern\w*|glas|eis"), ("#ffd15a", r"cheese|käse"), ("#6b3f26", r"chocolate|schokolade"),
         ("#c9a27a", r"cardboard|pappe"), ("#8f959b", r"stone|stein"), ("#efe6d6", r"bone|knochen|paper|papier"), ("#8a4a2c", r"rust|rusty|rostig\w*")]
# Das Hauptwort allein führt hier in die Irre
NOT = {"seal": r"wax|letter|royal|siegel", "cup": r"window|pane|broken|shard|magnifying|stained", "chest": r"hairy|bare|man", "nail": r"finger|toe", "map": r"card|credit|playing", "stone": r"music|band",
       "table": r"periodic|multiplication", "pipe": r"fishing|lightning|bag", "engine": r"search", "bulb": r"onion|garlic", "log": r"captain", "ring": r"boxing|fairy", "letter": r"alphabet", "bird": r"bath", "cat": r"litter", "mug": r"face", "hut": r"hat\b"}
# Zustände und Teile, die der Vorrat nicht zeigen kann. Zerbrochenes zeigt die Bewegung „break“.
STATES = r"\b(cut open|cutaway|cross section|inside|half|empty|burning|on fire|melt\w*|explod\w*|crowd|wreck\w*|ruins?|skeleton|remains|part of|aufgeschnitten|brennend\w*|geschmolzen\w*|leer\w*)\b"
AMOUNT = r"^.*?\b(?:pairs?|pieces?|sets?|heaps?|piles?|stacks?|lumps?|chunks?|blocks?|slabs?|bunch|bundles?|handful|rows?|haufen|stück|block|bündel) (?:of|von|aus)?\s*"


# Als Ende eines längeren Worts führen sie in die Irre: Hering, Hamburg, Eintrittskarte
ALONE = {"ring", "burg", "karte", "wagen", "schild", "erde", "schloss", "leiter", "rohr", "schuh"}


def _single(word):
    return word if word.endswith("ss") else word.rstrip("s")


ENGLISH, GERMAN = {}, {}
for _name, _words in WORDS.items():
    _en, _de = _words.split(" | ")
    ENGLISH.update({_single(w): _name for w in _en.split()})
    GERMAN.update({_single(w): _name for w in _de.split()})


def find(what):
    """„small iron needle on water“ -> {"stock": "needle"}, dazu "tint" für auffälliges Material. None = nicht im Vorrat."""
    text = re.sub(AMOUNT, "", str(what).lower().strip())
    if re.search(STATES, text):
        return None
    front = re.split(r",|\b(?:made|with|without|in|on|at|under|from|full|for|and|of|next|near|between|over|aus|mit|ohne|im|auf|und|von|neben)\b", text)[0]
    words = re.findall(r"[^\W\d_]+", front)
    if not words:
        return None
    head = _single(words[-1])
    name = ENGLISH.get(head) or GERMAN.get(head) or next((n for w, n in sorted(GERMAN.items(), key=lambda x: -len(x[0])) if len(w) > 3 and w not in ALONE and head.endswith(w)
                                                       and head != "schornstein"), None)
    if name == "helmet" and re.search(r"\b(viking|horned|horns|knight|iron|metal|wikinger|eisern\w*)\b", text):
        name = "horn_helmet"
    if not name or name in NOT and re.search(rf"\b({NOT[name]})", text):
        return None
    rest = re.sub(rf"\b{words[-1]}\b", "", text, count=1)
    material = " ".join(words[:-1]) + " " + " ".join(re.findall(r"(?:made (?:out )?of|aus) (\w+)", rest))
    tint = next((c for c, pat in TINTS if re.search(rf"\b({pat})\b", material)), None)
    same = {"stone", "ice", "bone", "coin", "cheese", "cup", "disc", "jar", "ring", "crown", "glasses", "bulb", "hut", "castle", "bottle", "crystal", "anvil", "letter", "map", "book"}      # sehen schon so aus
    return {"stock": name, **({"tint": tint} if tint and name not in same else {})}


def plain(what):
    """Zeigt der Vorrat das Ding ganz genau, also ohne besonderes Material oder besonderen Zustand? Dann braucht es kein eigenes Bild."""
    got = find(what)
    return bool(got) and "tint" not in got and not re.search(r"\b(giant|huge|tiny|broken|cracked|scratch\w*|weird|strange|made|with|and|on|in)\b|,", str(what).lower())
