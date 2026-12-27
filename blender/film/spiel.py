"""Die Handlungen für den Stil „Film“: Was eine Figur in einer Einstellung tut, dazu Gefühle, Requisiten und Ereignisse im Raum.

Eine Handlung ist eine Funktion (s, t, D) -> Haltung. t läuft von 0 bis D (Sekunden). Sie darf den Platz der Figur über s.ort_
(x, y, z, Drehung, im Raum der Spielstelle) verändern und mit s.greif(Hand, Ziel, Gewicht) Hände an Dinge führen."""
from orte import *  # noqa: F401,F403
import dinge  # noqa: E402  (den Weg dorthin öffnet figur.py)

sin, pi = math.sin, math.pi


def ab(t, a, b, art=""):
    """0 vor a, 1 nach b, dazwischen weich."""
    return float(ease((t - a) / (b - a), art))


def blinz(t, seed, d=.13):
    """Alle paar Sekunden ein Lidschlag."""
    u = (t + seed * 1.37 + .8) % 2.9
    return 1 - abs(u / d * 2 - 1) if u < d else 0


def klopfen(t, n=3, dt=.27, pause=1.25):
    """1 = Faust an der Tür, Dreierklopfen mit Pause."""
    t = t % (n * dt + pause)
    if t > n * dt:
        return 0
    u = (t % dt) / dt
    return ease(u / .35, "in") if u < .35 else 1 - smooth((u - .35) / .65)


# ---------------------------------------------------------------- Gefühle: Augen, Brauen, Mund, Kopf
FEEL = {
    "calm": (dict(lid=.15, bo=.05, bi=.07), "ruhig0", "ruhig1"),
    "happy": (dict(lid=.06, low=.16, bo=.10, bi=.09, hx=-3), "froh0", "froh1"),
    "sad": (dict(lid=.30, tilt=-20, bo=-.02, bi=.16, hx=11, tx=5), "traurig0", "traurig1"),
    "scared": (dict(lid=0, bo=.07, bi=.20, tilt=-8, hipz=-.02), "angst1", "angst0"),
    "shocked": (dict(lid=0, bo=.17, bi=.17, hx=-5, tx=-4), "schock1", "schock0"),
    "angry": (dict(lid=.24, tilt=22, bo=.10, bi=-.07, hx=5, tx=5), "wuetend0", "wuetend1"),
    "creepy": (dict(lid=0, bo=.10, bi=.10, hx=3), "lacht0", "lacht2"),
    "suspicious": (dict(lid=.42, low=.22, tilt=8, bo=.02, bi=-.02, hx=4), "ernst0", "ernst1"),
    "tired": (dict(lid=.52, bo=-.02, bi=.03, hx=9, tx=6), "ruhig0", "ruhig1"),
    "proud": (dict(lid=.30, low=.10, bo=.09, bi=.05, hx=-8, tx=-5), "froh0", "froh1"),
}


# ---------------------------------------------------------------- Handlungen
def stand(s, t, D):
    return dict(ty=1.6 * sin(t * .9 + s.nr * 2), aLo=9, aRo=9)


def talk(s, t, D):
    a, b = sin(t * 3.1 + s.nr), sin(t * 4.3 + 1)
    return dict(aRx=-34 - 14 * a, eR=-68 - 18 * b, aLx=-18 + 8 * b, eL=-46 + 10 * a, hx=2 + 3 * sin(t * 5.2), hy=4 * a, tx=3)


def _gang(s, t, D, tempo, amp, weg=0, weit=2.6):
    """Läuft auf die Spielstelle zu, bei weg von ihr fort."""
    tief = s.ort.weg == "tief"
    strecke = min(weit if tief else 2.1, tempo * D)
    u = min(t * tempo, strecke) if tief or D * tempo < 2.2 else strecke * t / D
    if tief:
        s.ort_[1] += u if weg else strecke - u
        s.ort_[0] *= .8
        s.ort_[1] += 1.5 * s.nr * (-1 if weg else 1)               # wer folgt, läuft dahinter
        s.ort_[3] = s.ort_[3] * .15 + (180 if weg else 0)
    else:                                       # im Zimmer quer durchs Bild, dort stehen hinten Möbel
        q = -1 if s.nr else 1
        if amp > 1:                             # rennt einmal quer durch den Raum
            strecke = 3.0
            u = strecke * t / D
        s.ort_[0] = q * (u - 1.5 if amp > 1 else u if weg else u - strecke) + s.ort_[0] * .4
        s.ort_[1] -= .25
        s.ort_[3] = q * (72 if weg or amp > 1 else 72 - 50 * ab(t, D - .5, D))
    s.schritt = u
    return s.f.walk(u / (.98 * s.f.scale * (1 + .25 * (amp > 1))), amp)


def walk(s, t, D):
    return _gang(s, t, D, 1.25, 1)


def leave(s, t, D):
    return _gang(s, t, D, 1.25, 1, 1)


def run(s, t, D):
    w = _gang(s, t, D, 3.3, 1.5, 0, 5.5)
    w.update(tx=13, eL=-88, eR=-88, aLx=w["aLx"] * 1.5, aRx=w["aRx"] * 1.5, hx=-8)
    return w


def flee(s, t, D):
    w = _gang(s, t, D, 3.3, 1.5, 1, 5.5)
    w.update(tx=13, eL=-88, eR=-88, aLx=w["aLx"] * 1.5, aRx=w["aRx"] * 1.5, hx=-4)
    return w


def sneak(s, t, D):
    w = _gang(s, t, D, .75, .75)
    w.update(aLx=-46 + w["aLx"] * .3, aRx=-46 + w["aRx"] * .3, eL=-78, eR=-78, aLo=2, aRo=2, tx=10, hx=-8, hz=16 * sin(t * 1.5), gx=14 * sin(t * 1.5 + .5), hipz=w["hipz"] - .05)
    s.hand = ("offen", "offen")
    return w


def knock(s, t, D):
    k = klopfen(t - .15) if t > .15 else 0
    s.hand = ("offen", "faust")
    return dict(aRx=-98 - 9 * k, eR=-70 + 42 * k, aRo=4, aLx=-2, hx=3 + 3 * k, tx=2 + 3 * k)


def _an_tuer(s, x, y):
    s.welt = (x, y, 0)
    s.drehung = 180


def open(s, t, D):                                                  # noqa: A001
    """Klinke drücken, Tür nach innen ziehen."""
    o = s.ort
    if not o.tuer or not o.griff:
        return grab(s, t, D)
    a = .30 * D
    auf = ab(t, a + .25, max(a + .7, D * .92))
    druck = ab(t, a, a + .22) * (1 - ab(t, a + .5, a + .8))
    o.griff.rotation_euler.y = R(-24 * druck)
    o.tuer.rotation_euler.z = R(-74 * auf)
    _an_tuer(s, .30 + .25 * auf, -1.05 - .62 * auf)
    s.hand = ("faust", "offen")
    s.greif("L", ("griff",), ab(t, 0, a * .9) * (1 - ab(auf, .55, .9)))
    return dict(hx=4, hz=-8, tx=3 - 6 * auf, aRx=-10, eR=-30)


def lock(s, t, D):
    o = s.ort
    if not o.tuer or not o.griff:
        return stand(s, t, D)
    zu = float(track([(.35, 0), (.62, .24, "in"), (.70, .22), (.8, .225)], t))
    o.riegel.location.x = zu
    _an_tuer(s, .02, -.66 / .8 * s.f.scale - .1)
    s.hand = ("faust", "offen")
    s.greif("L", ("welt", (.54 + zu, -.32, 1.93)), 1 - .75 * ab(t, 1.05, 1.5))
    return dict(hx=-10 if s.f.scale < .9 else 6, hz=-10, tx=-4 + 20 * zu, ty=2)


def peek(s, t, D):
    """Durch den Türspion schauen."""
    if not s.ort.tuer or not s.ort.griff:
        return sneak(s, t, D)
    u = ab(t, 0, min(1.5, D * .7))
    _an_tuer(s, -.02, -1.12 + .20 * u - .15 * (s.f.scale - .8))
    s.ort_[2] += .10 * u * (s.f.scale < .9)
    for n, x in (("L", .46), ("R", -.46)):
        s.greif(n, ("welt", (x, -.12, 1.55 * s.f.scale / .8)), 1)
    return dict(tx=2 + 9 * u, hx=2 - 10 * u * (s.f.scale < .9) + 6 * (s.f.scale >= .9), hz=-6 + 6 * u, aLo=12)


def listen(s, t, D):
    """Ohr an die Tür legen, sonst lauschend den Kopf drehen."""
    if s.ort.tuer and s.ort.griff:
        p = peek(s, t, D)
        p.update(hz=-66, hx=2, hy=-6, tx=8)
        return p
    return dict(hz=30 * ab(t, .1, .6) + 2 * sin(t * 2), hy=-10, aRx=-88, eR=-118, aRo=12, aLx=-6, tx=4)


def freeze(s, t, D):
    a = float(track([(.12, 0), (.28, 1, "out"), (9, 1)], t))
    s.hand = ("offen", "offen")
    z = .8 * sin(t * 43) * a
    return dict(aLx=-6 - 50 * a, aRx=-6 - 46 * a, eL=-16 - 84 * a, eR=-16 - 88 * a, aLo=8 - 12 * a, aRo=8 - 12 * a, hipz=.10 * sin(min(max(t - .12, 0) / .22, 1) * pi) - .03 * a, tx=-6 * a, ty=z, hx=-4 * a)


def turn(s, t, D):
    """Steht mit dem Rücken da und dreht sich langsam um."""
    a, b = ab(t, .15, D * .55), ab(t, .15 + D * .15, D * .8)
    s.ort_[3] += 180 * (1 - b)
    return dict(hz=52 * (a - b), tz=12 * (a - b), aLx=-6, aRx=-6, gx=20 * (a - b))


def shiver(s, t, D):
    z = 1.3 * sin(t * 40) * (.55 + .45 * sin(t * 2.3))
    s.hand = ("faust", "faust")
    s.greif("L", ("leib", (.16, -.40, 1.42 + .004 * z)), 1)
    s.greif("R", ("leib", (-.16, -.47, 1.30 + .004 * z)), 1)
    return dict(tx=7, ty=z, hx=5, hy=z * 1.5, hipz=-.03, lL=-3, lR=3)


def cry(s, t, D):
    z = 1.6 * sin(t * 15) * max(0, sin(t * 2.7))
    s.traenen = True
    s.hand = ("faust", "faust")
    w = ab(t, .5, .9) * (1 - ab(t, 1.9, 2.4))
    s.greif("L", ("leib", (-.25 + .05 * sin(t * 9), -.66, 2.06)), w)
    return dict(tx=9 + z, hx=13 - 5 * w, hy=4 * sin(t * 1.4), aLx=-14, eL=-24, aRx=-14, eR=-24, hipz=.012 * z)


def laugh(s, t, D):
    z = abs(sin(t * 9))
    s.mund = "lacht1" if z > .45 else "lacht0"
    return dict(tx=-7 + 5 * z, hx=-12 + 6 * z, hipz=.03 * z, aLx=-26, eL=-92, aLo=-6, aRx=-20 - 6 * z, eR=-72, zu=1 if sin(t * 1.7 + 1) > -.2 else 0, low=.2)


def wave(s, t, D):
    a = ab(t, 0, .35, "back")
    return dict(aRx=-8 - 142 * a, aRo=8 - 40 * a, eR=-20 - 28 * a + 22 * sin(t * 9) * a, hy=-5, ty=-2)


def point(s, t, D):
    a = ab(t, .12, .40, "back")
    s.hand = ("offen", "zeigen")
    return dict(aRx=-6 - 84 * a, aRo=8 - 2 * a, eR=-14 + 6 * a, tx=2 + 6 * a, tz=-10 * a, hx=2)


def count(s, t, D):
    """Zählen: Der Finger wandert von einem zum nächsten, der Kopf geht mit."""
    a, u = ab(t, .05, .30, "back"), smooth(t / max(D * .8, .1))
    s.hand, s.mund = ("offen", "zeigen"), s.zu_ if sin(t * 19) > 0 else s.auf
    return dict(aRx=-6 - 84 * a + 7 * abs(sin(t * 10)) * a, aRo=8, eR=-12, tx=3, tz=(16 - 34 * u) * a, hz=(10 - 24 * u) * a, hx=2 + 3 * abs(sin(t * 10)))


def hold(s, t, D):
    """Das Ding mit beiden Händen vor sich halten und zeigen."""
    a = ab(t, 0, .5, "back")
    s.ding_bei(0, -.66, 1.18 + .34 * a)
    return dict(tx=-2, hx=6 * (1 - a) + 2)


def read(s, t, D):
    """Auf das Ding in den Händen schauen."""
    s.ding_bei(0, -.56, 1.26, neig=-28)
    return dict(tx=5, hx=15, gz=-8, hz=3 * sin(t * 1.3))


def give(s, t, D):
    a = ab(t, .15, .65)
    s.ding_bei(.0, -.52 - .24 * a, 1.36)
    return dict(tx=2 + 6 * a, hx=2)


def phone(s, t, D):
    s.hand = ("offen", "faust")
    s.am_ohr = True
    s.greif("R", ("leib", (.62, -.22, 2.06)), ab(t, 0, .3))
    return dict(aRx=-60, eR=-100, hy=7, hx=3 + 2 * sin(t * 2), hz=-6, aLx=-20 - 6 * sin(t * 1.7), eL=-60)


def sit(s, t, D):
    s.sitzt = True
    return dict(lL=-86, lR=-86, kL=80, kR=84, lLo=5, lRo=5, aLx=-34, aRx=-32, eL=-44, eR=-46, aLo=2, aRo=2, tx=-3)


def sleep(s, t, D):
    s.liegt = 1
    return dict(aLx=-8, aRx=-8, aLo=10, aRo=10, eL=-16, eR=-16, hz=10, hx=8, zu=1 if s.gefuehl in ("calm", "happy", "tired", "sad") else 0)


def wake(s, t, D):
    """Schläft, reißt die Augen auf und fährt hoch."""
    a = ab(t, D * .30, D * .30 + .35, "out")
    s.liegt = 1
    return dict(tx=62 * a, hx=8 - 12 * a, aLx=-8 - 30 * a, aRx=-8 - 30 * a, eL=-16 - 30 * a, eR=-16 - 30 * a, aLo=10, aRo=10, zu=0 if t > D * .22 else 1, lid=0)


def look_up(s, t, D):
    a = ab(t, .1, min(.9, D * .6))
    return dict(hx=4 - 30 * a, tx=-6 * a, gz=8 * a, aLo=10, aRo=10)


def look_around(s, t, D):
    a = sin(t * 1.9 + .3)
    return dict(hz=38 * a, tz=10 * a, gx=16 * sin(t * 1.9 + .7), hx=2, aLx=-12, aRx=-12, eL=-34, eR=-34)


def stare(s, t, D):
    """Reglos stehen. Wer unheimlich schaut, legt dabei langsam den Kopf schief."""
    s.leben = .15
    if s.gefuehl not in ("creepy", "suspicious"):
        return dict(eL=-10, eR=-10, hx=4 * ab(t, 0, D), tx=3 * ab(t, 0, D))
    n = ab(t, D * .25, D * .8)
    return dict(hy=-38 * n, eL=-6, eR=-6, aLo=5, aRo=5, hx=2)


def hide(s, t, D):
    a = ab(t, 0, .45)
    s.hand = ("faust", "faust")
    return dict(hipz=-.40 * a, lL=-92 * a, kL=112 * a, lR=-84 * a, kR=106 * a, tx=20 * a, hx=8 * a, aLx=-6 - 76 * a, eL=-20 - 96 * a, aRx=-6 - 76 * a, eR=-20 - 96 * a, aLo=8 - 10 * a, aRo=8 - 10 * a, ty=.8 * sin(t * 37) * a)


def kneel(s, t, D):
    a = ab(t, 0, .5)
    return dict(hipz=-.42 * a, lL=-88 * a, kL=88 * a, lR=2 * a, kR=86 * a, tx=12 * a, hx=12 * a, aLx=-20 - 18 * a, eL=-40, aRx=-20 - 22 * a, eR=-30)


def fall(s, t, D):
    """Rudert mit den Armen und kippt nach hinten um."""
    a, b = ab(t, .1, .4), ab(t, .4, .85, "in")
    s.kippt = b
    return dict(aLx=-90 * a + 30 * sin(t * 18) * (1 - b), aRx=-90 * a - 30 * sin(t * 18) * (1 - b), aLo=30, aRo=30, eL=-20, eR=-20, lL=-18 * b, lR=-30 * b, kL=20 * b, kR=34 * b, tx=-8 * a, hx=10 * b)


def cheer(s, t, D):
    z = abs(sin(t * 6.2))
    s.hand = ("faust", "faust")
    return dict(aLx=-160, aRx=-160, aLo=-26, aRo=-26, eL=-22 - 26 * z, eR=-22 - 26 * z, hipz=.20 * z, kL=18 * (1 - z), kR=18 * (1 - z), lL=-9 * (1 - z), lR=-9 * (1 - z), hx=-10)


def shrug(s, t, D):
    a = ab(t, .1, .35, "back")
    return dict(aLx=-20 * a, aRx=-20 * a, aLo=8 + 26 * a, aRo=8 + 26 * a, eL=-14 - 76 * a, eR=-14 - 76 * a, hy=10 * a, hipz=.012 * a)


def think(s, t, D):
    s.hand = ("offen", "zeigen")
    s.greif("R", ("leib", (.14, -.56, 1.66)), 1)
    s.greif("L", ("leib", (.18, -.42, 1.34)), 1)
    return dict(hy=9, hx=-4, gz=8, gx=12, hz=6 * sin(t * .9))


def whisper(s, t, D):
    a = ab(t, 0, .4)
    s.greif("R", ("leib", (.36, -.62, 1.98)), a)
    return dict(tx=11 * a, hy=6, hz=-10 * a, hx=2 * sin(t * 5), aLx=-6)


def grab(s, t, D):
    a = ab(t, .25, .55, "out")
    s.hand = ("offen", "faust" if t > .52 else "offen")
    return dict(aRx=-20 - 70 * a, eR=-70 + 62 * a, aRo=4, tx=4 + 11 * a, tz=-12 * a, aLx=10 * a, lR=-14 * a, lL=8 * a)


def push(s, t, D):
    a = ab(t, .25, .45, "out") * (1 - .4 * ab(t, .7, 1.1))
    return dict(aLx=-86, aRx=-86, eL=-96 + 88 * a, eR=-96 + 88 * a, aLo=2, aRo=2, tx=2 + 14 * a, lR=-16 * a, lL=10 * a)


def hug(s, t, D):
    s.nah = ab(t, 0, .5)
    return dict(aLx=-84 * s.nah, aRx=-74 * s.nah, eL=-44, eR=-52, aLo=10, aRo=10, tx=5, hy=9, zu=ab(t, .6, .7))


def argue(s, t, D):
    a, b = sin(t * 8), sin(t * 3.3)
    s.hand = ("faust", "zeigen")
    return dict(aRx=-66 - 16 * a, eR=-58 + 16 * a, aRo=6, aLx=-20 + 10 * b, eL=-70, aLo=16, tx=8 + 3 * a, hx=4 + 3 * a, hz=5 * b)


def eat(s, t, D):
    k = .5 + .5 * sin(t * 4.2)
    s.ding_bei(.05, -.50, 1.46 + .22 * k, haende="R")
    return dict(aLx=-20, eL=-50, hx=5 - 4 * k, tx=3)


def work(s, t, D):
    """Mit den Händen auf etwas vor sich arbeiten: tippen, kochen, suchen."""
    return dict(aLx=-42 + 5 * sin(t * 11), aRx=-42 + 5 * sin(t * 13 + 1), eL=-62, eR=-62, aLo=-4, aRo=-4, tx=8, hx=14, gz=-6)


def dance(s, t, D):
    a = sin(t * 6.3)
    return dict(ty=8 * a, hy=-7 * a, tz=10 * sin(t * 3.15), aLx=-70 - 30 * a, aRx=-70 + 30 * a, eL=-80, eR=-80, aLo=16, aRo=16, lL=-14 * max(0, a), kL=30 * max(0, a), lR=-14 * max(0, -a), kR=30 * max(0, -a), hipz=-.02 + .05 * abs(a))


def crossed(s, t, D):
    s.hand = ("faust", "faust")
    s.greif("L", ("leib", (.24, -.38, 1.40)), 1)
    s.greif("R", ("leib", (-.24, -.46, 1.36)), 1)
    return dict(tx=-4, hx=2, hy=3 * sin(t * 1.1))


HANDLUNGEN = {f.__name__: f for f in (stand, talk, walk, leave, run, flee, sneak, knock, open, lock, peek, listen, freeze, turn, shiver, cry, laugh, wave,
                                      point, hold, read, give, phone, sit, sleep, wake, look_up, look_around, stare, hide, kneel, fall, cheer, shrug, think,
                                      whisper, grab, push, hug, argue, eat, work, dance, crossed, count)}
AN_DER_TUER = ("open", "lock", "peek", "listen")
MIT_DING = ("hold", "read", "give", "eat")


# ---------------------------------------------------------------- Requisiten
def _S():
    fest = {}

    def S(color, art="matt"):
        k = (color, art)
        if k not in fest:
            kw = dict(matt=dict(rough=.6), stoff=dict(rough=.9), glanz=dict(rough=.3, coat=.4), metall=dict(rough=.3, metal=.8), licht=dict(rough=.5, emit=1.0))[art]
            fest[k] = mat(art, color, **kw)
        return fest[k]
    return S


def zeilen(wort, breit=10):
    """Kurzer Text auf höchstens drei Zeilen."""
    L = [""]
    for w in wort.split():
        if L[-1] and len(L[-1]) + len(w) + 1 > breit:
            L.append(w)
        else:
            L[-1] = (L[-1] + " " + w).strip()
    return L[:3]


def _schrift(p, wort, b, h, y, col="#1d2036"):
    L = zeilen(wort.upper())
    g = min(2 * h / (len(L) + .5), 4.3 * b / max(map(len, L)))
    for i, w in enumerate(L):
        text(w, g, P("#b3201c" if len(L) > 1 and i == len(L) - 1 else col, .9), p, (0, y, ((len(L) - 1) / 2 - i) * g * 1.02), (90, 0, 0), ext=.001, font=HAND)


def note(p, wort):
    box((.44, .006, .33), P("#f5efdc", .85, emit=.06), p, bev=0)
    if wort:
        return _schrift(p, wort, .40, .29, -.010)
    for i in range(5):                          # unleserliche Zeilen
        wire([(-.34 + j * .05, -.012, .20 - i * .10 + .012 * sin(j * 2.1 + i)) for j in range(14 - 3 * (i == 4))], .005, P("#1d2036", .9), p)


def handy(p, wort):
    box((.24, .03, .44), P("#23262f", .3, .4), p, bev=.05)
    box((.21, .006, .39), mat("anzeige", "#e9f2ff", .4, emit=1.3, emitcol="#dfeaff"), p, (0, -.030, 0), bev=0)
    if wort:
        box((.195, .006, .21), P("#3f9a50", .6, emit=.4), p, (0, -.038, .12), bev=.03)
        L = zeilen(wort, 8)
        g = min(.40 / (len(L) + .4), .78 / max(map(len, L)))
        for i, w in enumerate(L):
            text(w, g, P("#ffffff", .6, emit=1), p, (0, -.046, .12 + ((len(L) - 1) / 2 - i) * g), (90, 0, 0), ext=.001, font=HAND)
    else:
        for z, x in ((.22, -.04), (.08, .04), (-.06, -.04)):
            box((.13, .006, .045), P("#58b868" if x < 0 else "#b8c4d8", .6, emit=.4), p, (x, -.038, z), bev=.03)


def foto(p, wort):
    box((.36, .008, .42), P("#f8f4ea", .7), p, bev=.01)
    box((.30, .004, .29), P("#7a94a8", .6), p, (0, -.010, .07), bev=0)
    for x, c, h, s in ((-.12, "#f0b98f", "#5a3420", 1), (.11, "#f0b98f", "#20191f", .85)):
        box((.10 * s, .003, .12 * s), P("#c9403e" if x < 0 else "#3f7fd0"), p, (x, -.016, -.13), bev=0)
        sphere(.085 * s, P(c), p, (x, -.018, .06), s=(1, .06, 1))
        sphere(.09 * s, P(h), p, (x, -.016, .10), s=(1, .05, .8))


def puppe(p, wort, kleid="#a84a5a", haar="#8a4a24"):
    """Alte Stoffpuppe mit Knopfaugen."""
    box((.13, .09, .17), P(kleid, .95), p, (0, 0, -.12), bev=.06)
    box((.17, .14, .15), P("#e8d2b0", .95), p, (0, 0, .20), bev=.11)
    for x in (-1, 1):
        cyl(.035, .012, P("#15151c", .3, .5), p, (x * .07, -.145, .21), (90, 0, 0), bev=.004)
        box((.04, .04, .13), P(kleid, .95), p, (x * .19, 0, -.08), (0, -x * 30, 0), bev=.035)
        box((.045, .05, .11), P("#e8d2b0", .95), p, (x * .08, 0, -.37), bev=.035)
        for i in range(3):
            box((.03, .03, .13), P(haar, .95), p, (x * (.17 + .02 * i), -.02 + .05 * i, .16), (0, -x * 12, 0), bev=.028)
    wire([(-.08, -.148, .10), (0, -.155, .075), (.08, -.148, .10)], .008, P("#5a1f1a"), p)
    box((.18, .15, .06), P(haar, .95), p, (0, .02, .34), bev=.055)


def taschenlampe(p, wort):
    cyl(.06, .20, P("#30323e", .4, .3), p, (0, .05, 0), (90, 0, 0))
    cyl(.10, .06, P("#e8b030", .4, .3), p, (0, -.20, 0), (90, 0, 0))
    cyl(.085, .01, mat("strahl", "#fff6d8", .4, emit=10, emitcol="#fff0c0"), p, (0, -.262, 0), (90, 0, 0), bev=0)


def kiste(p, wort):
    B = P("#b08a58", .9)
    box((.34, .26, .24), B, p, bev=.015)
    box((.05, .262, .242), P("#d8c090", .7), p, bev=.01)
    if wort:
        box((.24, .004, .10), P("#f5efdc", .9), p, (0, -.264, 0), bev=0)
        _schrift(p, wort, .22, .09, -.272)


def tasche(p, wort):
    box((.32, .15, .22), P("#5a3a2a", .6, .15), p, bev=.08)
    wire([(-.16, 0, .20), (-.12, 0, .38), (.12, 0, .38), (.16, 0, .20)], .025, P("#3a241a", .5), p)
    box((.06, .02, .05), P("#d9a441", .3, metal=1), p, (0, -.15, .06), bev=.015)


def tafel(p, wort):
    box((.50, .02, .34), P("#e8b030", .5), p, bev=.03)
    box((.46, .004, .30), P("#fbf3dc", .7), p, (0, -.021, 0), bev=.02)
    _schrift(p, wort or "!", .43, .26, -.028)


def messer(p, wort):
    box((.035, .012, .13), P("#4a2e22", .5), p, (0, 0, -.16), bev=.02)
    box((.045, .005, .20), P("#d8dde4", .15, metal=1), p, (.005, 0, .17), bev=.004)


EIGENE = {"note": note, "letter": note, "phone": handy, "photo": foto, "doll": puppe, "flashlight": taschenlampe, "box": kiste, "bag": tasche, "sign": tafel, "knife": messer}
AUS_DINGE = ("money", "ring", "gift", "cake", "food", "coffee", "laptop", "trophy", "key", "skull", "bomb", "heart")
HALB = {"note": (.44, .12), "letter": (.44, .12), "phone": (.24, .12), "photo": (.34, .1), "sign": (.48, .1), "box": (.36, 0), "bag": (.33, 0), "knife": (.03, .16), "doll": (.17, .1), "flashlight": (.07, 0)}


def ding(name, wort=""):
    """Requisite, Mitte = Nullpunkt, Vorderseite nach -y. Gibt (Leerobjekt, halbe Breite für die Hände, Tiefe des Griffs) zurück."""
    e = empty((0, 0, 0))
    e["frei"] = 1
    if name in EIGENE:
        EIGENE[name](e, wort)
        return (e, *HALB[name])
    vorher = set(bpy.data.objects)
    dinge.DINGE[name](_S())
    for o in set(bpy.data.objects) - vorher:
        if o.parent is None:
            o.parent = e
    e.scale = (.52,) * 3
    i = empty((0, 0, 0))
    i["frei"] = 1
    e.parent = i
    return i, .27, .05


# ---------------------------------------------------------------- Ereignisse im Raum
def ereignis(name, ort, licht):
    """-> Funktion(t, D), die Tür oder Lichter bewegt. licht = Lichter mit ihrer vollen Kraft."""
    def hell(f):
        for l, e in licht:
            l.data.energy = e * f
    if name == "knock" and ort.tuer:
        return lambda t, D: setattr(ort.tuer.rotation_euler, "z", R(-.9 * klopfen(t - .1) if t > .1 else 0))
    if name == "handle" and ort.griff:
        return lambda t, D: setattr(ort.griff.rotation_euler, "y", R(-22 * max(0, sin(t * 7)) * ab(t, .15, .4)))
    if name == "door_opens" and ort.tuer:
        return lambda t, D: setattr(ort.tuer.rotation_euler, "z", R(-70 * ab(t, .2, max(1.2, D * .9))))
    if name == "lights_out":
        return lambda t, D: hell(1 if t < .45 else .5 if .52 < t < .58 else .02)
    if name == "flicker":
        return lambda t, D: hell(.12 if sin(t * 31) + sin(t * 17 + 1) > .9 else 1)
    if name == "thunder":
        b = bpy.data.lights.new("blitz", "SUN")
        b.color, b.angle = rgb("#cfdcff"), .02
        link(bpy.data.objects.new("blitz", b)).rotation_euler = (R(50), 0, R(-40))
        return lambda t, D: setattr(b, "energy", 9 * max(0, 1 - abs(t - .30) / .07) + 6 * max(0, 1 - abs(t - .48) / .12))
    return lambda t, D: None


EREIGNISSE = ("knock", "handle", "door_opens", "lights_out", "flicker", "thunder")
