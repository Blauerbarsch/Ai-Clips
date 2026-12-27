"""Rechnet die Einstellungen eines Films: python drehen.py auftrag.json

auftrag.json: {"out": Ordner, "width", "height", "fps", "samples", "device": "auto"|"cpu", "shots": [Einstellung, ...], "stills": null oder [Anteil, ...]}
Einstellung: {"id", "dur", "place", "time", "camera", "event", "thing", "text", "actors": [{"look", "act", "feel", "talk"}],
              "group": null oder {"what", "n", "extra": das letzte ist dazugekommen, "tags": Nummern einblenden, "view": 0 von links, 1 frontal, 2 von rechts}}
Je Bild entsteht out/<id>/0000.jpg. Der Fortschritt kommt als JSON-Zeilen auf die Standardausgabe. Vorhandene Bilder bleiben."""
import builtins
import json
import time

from gruppen import *  # noqa: F401,F403


class Spieler:
    """Eine Figur in einer Einstellung: Platz, Handlung, Gefühl und Requisite."""
    PLATZ = {1: ((0, 0, 0),), 2: ((-.66, 0, 42), (.66, 0, -42)), 3: ((-.86, 0, 46), (.86, 0, -46), (0, .95, 0))}

    def __init__(s, ort, a, nr, n, sache):
        s.ort, s.nr, s.act, s.gefuehl, s.redet = ort, nr, a.get("act", "stand"), a.get("feel", "calm"), a.get("talk")
        s.tu, (s.miene, s.zu_, s.auf) = HANDLUNGEN.get(s.act, stand), FEEL.get(s.gefuehl, FEEL["calm"])
        s.platz, s.sache = Spieler.PLATZ[n][nr], sache
        s.f = figur(a.get("look", {}), (0, 0, 0), 0, ort.anker, tuple(dict.fromkeys((s.zu_, s.auf, "lacht0", "lacht1", "ruhig0"))), a.get("nr", nr))
        s.tropfen = [sphere(.016, mat("traene", "#bfe4ff", .05, coat=1, emit=.05), s.f.k, s=(1, .6, 1.5)) for _ in range(4)] if s.act == "cry" else []
        s.stuhl = None
        if s.act == "sit" and not ort.sitz or s.act == "sit" and nr:
            x, y, d = s.platz
            s.stuhl = stuhl(ort.anker, (x, y, 0))

    def greif(s, n, ziel, w):
        s.griffe.append((n, ziel, w))

    def ding_bei(s, x, y, z, neig=0, haende="LR"):
        s.halt = (x, y, z, neig, haende)

    def bild(s, t, D):
        s.ort_, s.griffe, s.halt = [*s.platz[:2], 0, s.platz[2]], [], None
        s.hand, s.leben, s.mund, s.welt, s.drehung = ("offen", "offen"), 1, None, None, None
        s.sitzt = s.am_ohr = s.traenen = False
        s.liegt = s.kippt = s.nah = s.schritt = 0
        pose = dict(s.tu(s, t, D))
        # das Gefühl kommt kurz nach dem Schnitt ins Gesicht, so sieht man die Regung
        g = ab(t, .04, .30, "back") if s.gefuehl in ("shocked", "scared", "angry", "happy") else 1
        for k, v in s.miene.items():
            pose[k] = pose[k] + v * g if k in pose and k not in ("lid", "zu") else REST.get(k, 0) + (v - REST.get(k, 0)) * g if k not in pose else pose[k]
        pose.setdefault("zu", blinz(t, s.nr + 1) if s.gefuehl != "creepy" else 0)
        f, k = s.f, s.f.scale
        x, y, z, d = s.ort_
        root = f.root
        if s.welt:                                        # feste Stelle in der Welt, etwa vor der Tür
            v = s.ort.anker.matrix_world.inverted() @ Vector(s.welt)
            x, y, z, d = v.x, v.y, z, 0
        if s.nah:
            x *= 1 - .45 * s.nah
            d *= 1 + .7 * s.nah
        if s.sitzt:
            hoch = s.ort.sitz[2] if s.ort.sitz and not s.nr else .64
            if s.ort.sitz and not s.nr:
                v = s.ort.anker.matrix_world.inverted() @ Vector((s.ort.sitz[0], s.ort.sitz[1], 0))
                x, y, d = v.x, v.y, 0
            pose["hipz"] = (hoch + .16) / k - HIP
            pose["hipy"] = .10
        kipp = 0
        if s.liegt:
            if s.ort.bett and not s.nr:
                v = s.ort.anker.matrix_world.inverted() @ Vector(s.ort.bett)
                x, y, z, d = v.x, v.y - .55, v.z + .10, 0
            else:
                y, z, d = y - 1.0, .26, 20
            kipp = -90
        if s.kippt:
            kipp, z = -82 * s.kippt, .22 * s.kippt
        root.location, root.rotation_euler = (x, y, z), (R(kipp), 0, R(d))
        f.set(pose, t, s.leben, s.nr * 3)
        f.hand("L", s.hand[0])
        f.hand("R", s.hand[1])
        f.mouth(s.mund or (s.auf if s.redet and sin(t * 24) * sin(t * 7 + 1) > -.15 else s.zu_))
        for n, ziel, w in s.griffe:
            if ziel[0] == "griff":
                bpy.context.view_layer.update()
                p = s.ort.griff.matrix_world @ Vector((-.16, -.13, 0))
            elif ziel[0] == "leib":
                bpy.context.view_layer.update()
                p = f.up.matrix_world @ (Vector(ziel[1]) - Vector((0, 0, NECK)))
            else:
                p = Vector(ziel[1])
            f.reach(n, p, w)
        s.requisite(t)
        for i, o in enumerate(s.tropfen):
            q, u = -1 if i % 2 else 1, (t * .7 + i * .37) % 1
            o.location, o.scale = (q * (.21 + .05 * u), -.415 + .01 * u, -.06 - .30 * u * u), (min(u * 5, 1),) * 3

    def requisite(s, t):
        if not s.sache:
            return
        e, halb, tief = s.sache
        bpy.context.view_layer.update()
        M = s.f.root.matrix_world
        if s.am_ohr:
            e.matrix_world = s.f.E["R"].matrix_world @ Matrix.Translation((0, -.05, -.46)) @ Matrix.Rotation(R(90), 4, "Z") @ Matrix.Scale(.7, 4)
            return
        x, y, z, neig, haende = s.halt or (.0, -.60, 1.30, 0, "LR")
        e.matrix_world = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(neig + 2 * sin(t * 1.7)), 4, "X") @ Matrix.Rotation(R(3 * sin(t * 1.3)), 4, "Y")
        bpy.context.view_layer.update()
        for n, q in (("L", -1), ("R", 1)):
            if n in haende:
                s.f.hand(n, "faust")
                s.f.reach(n, e.matrix_world @ Vector((q * halb, .05, -tief)), 1)


# ---------------------------------------------------------------- Kamera
# Name: (Winkel zur Seite, Abstand, Höhe, Höhe des Ziels, Brennweite). Winkel 0 = von vorn, 180 = von hinten.
KAMERA = {"wide": (14, 5.2, 2.0, 1.35, 35), "medium": (-16, 3.5, 1.95, 1.62, 38), "face": (16, 2.35, None, None, 42), "push_in": (-8, 3.3, 1.9, None, 38), "low": (22, 2.6, .35, 1.75, 27),
          "high": (-24, 2.7, 4.2, 1.0, 30), "behind": (158, 2.7, 2.35, 1.55, 28), "side": (74, 3.0, 1.9, 1.65, 38), "thing": (12, 1.75, None, None, 40), "peephole": (0, 1, 2, 2, 20),
          "group": (7, 5.4, None, None, 35)}


def kamera(ort, shot, S, sache, breit, gruppe=None):
    """-> Funktion(t, D), die die Kamera setzt. Bleibt immer im Raum und verlängert oder verkürzt dafür die Brennweite."""
    name = shot.get("camera", "medium")
    name = name if name in KAMERA else "medium"
    acts = [s.act for s in S]
    if name == "peephole":
        cam = Cam(20)
        c = cam.c
        c.type, c.panorama_type, c.fisheye_fov, c.fisheye_lens = "PANO", "FISHEYE_EQUISOLID", R(150), 11.0
        c.sensor_fit, c.sensor_width = "HORIZONTAL", 24
        return lambda t, D: cam.at((0, .14, 2.05), (0, 2, 1.95), t=t, hand=.002)
    if gruppe and (name == "group" or name in ("behind", "wide") or name in ("medium", "side", "low") and gruppe.n <= 3 or shot.get("place") == "porch" or not S):
        return gruppenkamera(ort, shot, S, gruppe, breit)
    name = "wide" if name == "group" else name
    if any(a in AN_DER_TUER for a in acts) and ort.griff and name != "behind":
        name = "tuer"
    if name == "side" and (len(S) > 1 or "phone" in acts):              # die zweite Figur oder das Telefon wäre vor dem Gesicht
        name = "medium"
    if ort.griff and (not S and shot.get("event") in ("knock", "handle", "door_opens") or shot.get("event") == "door_opens" and name != "tuer"):
        name = "blick_tuer"
    if any(a in ("sleep", "wake", "fall") for a in acts) and name in ("wide", "medium", "side", "behind", "low"):
        name = "liegt"
    cam = Cam(35, 2.8 if name in ("face", "thing") else 4.5)
    held, seite = S[0] if S else None, -1 if shot.get("nr", 0) % 2 else 1
    if held and name == "side" and ort.weg == "quer" and held.act in ("walk", "sneak", "run"):
        seite = 1                                                      # von dort, wohin die Figur läuft

    def kopfhoehe(s):
        return (HIP + (NECK - HIP) + .44 + s.f.p["hipz"]) * s.f.scale + s.f.root.location.z

    def ziel(t):
        """Mitte der Handlung in Weltkoordinaten und die Höhe des Kopfs."""
        if not S:
            return Vector((0, 0, 0)), 2.0
        P_ = [s.f.root.location for s in S[:2]]
        if name in ("face", "thing", "push_in"):
            P_ = P_[:1]
        m = sum((Vector((p.x, p.y, 0)) for p in P_), Vector()) / len(P_)
        return m, kopfhoehe(held)

    def heraus(p, z):
        """Steckt die Kamera in einem Möbel, rückt sie auf die Figur zu, bis sie frei ist."""
        weg = (z - p).normalized() * .08
        for _ in range(30):
            if not any(all(a[k] - .10 < p[k] < b[k] + .10 for k in range(3)) for a, b in ort.moebel):
                break
            p = p + weg
        return p

    def setze(t, D):
        bpy.context.view_layer.update()
        A, u = ort.anker.matrix_world, smooth(t / D)
        if name == "tuer":
            w = ort.tuer.rotation_euler.z
            p = Vector((1.55, -2.7 + .2 * u, 2.3)) if "lock" in acts else Vector((1.72 - .14 * u, -2.75 + .35 * u, 2.35)) if "open" in acts or "lock" in acts else Vector((1.72 - .12 * u, -.24, 2.02)) if held.f.scale < .9 else Vector((2.05 - .12 * u, -2.0, 2.45))
            q = held.f.neck.matrix_world.translation if "open" not in acts and "lock" not in acts else Vector((.12, -.5 + .3 * w, 1.95))
            cam.at(p, q + Vector((0, .05, 0)), t=t, focus=held.f.neck.matrix_world.translation, lens=27 if "open" in acts else 29 + 3 * u, roll=-2)
            return
        if name == "blick_tuer":
            p = Vector((1.05 - .2 * u, -3.3 + .7 * u, 2.0)) if not S else Vector((1.5, -5.4 + .3 * u, 2.3))
            cam.at(p, (0, 0, 1.85), t=t, focus=(0, 0, 1.9), lens=30, roll=-2)
            return
        if name == "liegt":
            k = held.f.k.matrix_world.translation
            m = held.f.tor.matrix_world.translation.lerp(k, .45)
            p = m + A.to_3x3() @ Vector((seite * .9 + .5, -2.6 + .3 * u, 1.9 - .2 * u))
            cam.at(p, m, t=t, focus=k, lens=32)
            return
        az, ab_, h, zh, linse = KAMERA[name]
        m, kopf = ziel(t)
        if len(S) > 1 and name in ("wide", "medium", "side", "low", "high", "behind"):
            ab_ *= 1.22 if name in ("medium", "low", "side") else 1.05
        if not S:
            zh = 1.7
        h, zh = kopf - .12 if h is None else h * (held.f.scale if held and name != "high" else 1), kopf - .02 if zh is None else zh * (held.f.scale if held else 1)
        dreh = 0
        if name in ("face", "push_in", "thing") and held:                  # von dort, wohin die Figur schaut
            dreh = held.f.root.rotation_euler.z * .55
            dreh = dreh if abs(math.degrees(dreh)) < 95 else 0
        if name == "face" and held:                                       # geht beim Setzen und Verstecken mit
            m = A.inverted() @ held.f.neck.matrix_world.translation
            m.z = 0
        if name == "push_in":
            ab_ = 3.6 - 1.5 * u
            zh = kopf - .02 - .25 * (1 - u)
        if name == "thing" and sache:
            m = A.inverted() @ sache[0].matrix_world.translation
            zh, h = m.z + .10, m.z + .34
            m.z = 0
        w = R(az * seite) + dreh
        r = ab_ * (1.03 - .06 * u)
        steh = Vector((m.x * (1 if ort.weg == "tief" else .45), m.y, 0))
        aus = lambda w_: A @ (steh + Vector((math.sin(w_) * r, -math.cos(w_) * r, h)))       # noqa: E731
        z = A @ (m + Vector((0, 0, zh)))
        x0, x1, y0, y1 = ort.raum
        fest = lambda p: Vector((min(max(p.x, x0), x1), min(max(p.y, y0), y1), p.z))        # noqa: E731
        p = fest(aus(w))
        if (p - z).length < .5 * ab_ and name in ("wide", "medium", "low", "high", "side"):      # vorn ist kein Platz: von hinten
            p = fest(aus(R(152 * seite)))
        if name == "side" and held and ort.drin:                          # an der Wand rutscht die Kamera sonst hinter die Figur
            hinten = lambda q: (A.inverted() @ q).y > m.y + .15                              # noqa: E731
            if hinten(p):
                p = next((q for q in (fest(aus(R(g_ * seite) + dreh)) for g_ in (-74, 50, -50, 30, -30, 0)) if not hinten(q)), p)
        p = heraus(p, z)
        nah = max((p - z).length, .5) / math.hypot(r, h - zh)
        linse = max(18, linse * min(1, nah)) * (1.12 if breit else 1)
        cam.at(p, z, t=t, focus=(held.f.k.matrix_world @ Vector((0, -.4, 0))) if held and name not in ("thing",) else z, lens=linse, roll=1.5 * sin(shot.get("nr", 0) * 2.4) if name in ("low", "behind", "high") else 0)
    return setze


def gruppenkamera(ort, shot, S, gruppe, breit):
    """Zeigt alles, was dort steht, und wer davor steht: Die Brennweite richtet sich nach den äußersten Punkten."""
    cam, art = Cam(35, 8), (shot.get("group") or {}).get("view", 0)
    seite, x0, x1, y0, y1 = -1 if art == 2 else 1, *ort.raum
    A = ort.anker.matrix_world.copy()

    def setze(t, D):
        bpy.context.view_layer.update()
        P_ = list(gruppe.ecken)
        for s in S:
            q = s.f.root.location
            P_ += [A @ Vector((q.x + k * .55 * s.f.scale, q.y, z)) for k in (-1, 1) for z in (.05, 2.75 * s.f.scale)]
        lo, hi = Vector(map(min, zip(*P_))), Vector(map(max, zip(*P_)))
        z = (lo + hi) / 2
        w, u = R((5, 9, 3)[art] * seite), smooth(t / D)
        hoch = z.z + (1.0, .2, 1.5)[art] + (min(.7 + .9 * (gruppe.reihen - 1), 2.6) if gruppe.h < 1.6 else 2.0 if gruppe.flach else 0)
        r = max(5.4, (hi.y - lo.y) / 2 + 3.4) * (1 - .05 * u)
        q = A.to_3x3() @ Vector((math.sin(w) * r, -math.cos(w) * r, 0))
        if shot.get("place") == "porch":                               # unter dem Vordach bleiben
            hoch = 2.5
        p = Vector((min(max(z.x + q.x, x0), x1), min(max(z.y + q.y, y0), y1), hoch))
        B = (z - p).to_track_quat("-Z", "Y").to_matrix().inverted()
        linse = 42
        for e in P_:
            v = B @ (e - p)
            tief = max(-v.z, .3)
            linse = min(linse, 18 * .90 * tief / max(abs(v.y), .01), 18 * .92 * SEITEN * tief / max(abs(v.x), .01))
        cam.at(p, z, t=t, focus=gruppe.punkte[0] + Vector((0, 0, gruppe.h * .7)), lens=max(11, linse))
    return setze


SEITEN = 9 / 16         # Breite durch Höhe des Bilds, main() setzt es


def einstellung(shot, breit):
    """Baut die Szene einer Einstellung und gibt die Funktion zurück, die sie auf eine Zeit stellt."""
    zeit = shot.get("time") if shot.get("time") in HIMMEL else "day"
    guck = shot.get("camera") == "peephole"
    platz = "porch" if guck else shot.get("place") if shot.get("place") in ORTE else "living"
    neu(*HIMMEL[zeit])
    if guck:
        fall = vorplatz(zeit)
        tuerlicht = punkt((-.9, .4, 3.4), 125, "#ffbe78", .15)
        ort = Ort((-3, 3, .14, 7), (0, 1.12, 0), 0, False, schnee=fall, lampen=[tuerlicht])
    else:
        ort = ORTE[platz](zeit)
    leute, g = shot.get("actors", [])[:3], shot.get("group") or {}
    gruppe = Gruppe(g, ort, breit, g.get("tags")) if g.get("what") in GRUPPEN else None
    sache = ding(shot["thing"], shot.get("text", "")) if shot.get("thing") and (shot["thing"] in EIGENE or shot["thing"] in AUS_DINGE) else None
    ort.moebel = moebel()
    S = [Spieler(ort, a, i, len(leute[:3]), sache if i == 0 else None) for i, a in enumerate(leute)]
    if len(S) > 1 and S[0].act == "open" and ort.griff:                  # wer vor der Tür steht, wartet draußen
        for s in S[1:]:
            s.platz = (s.platz[0] * .3 + .2, -4.0 - .1 * s.nr, 180)
        spot((.4, 3.2, 3.4), (0, .6, 1.6), 300, "#8fb0ff", 50)
        spot((.9, -1.2, 2.9), (.2, 1.1, 1.9), 150, "#ffd2a0", 40)
    if ort.griff and any(s.act in AN_DER_TUER for s in S):                # an der Tür ist es sonst zu dunkel für das Gesicht
        spot((1.7, -1.9, 3.1), (0, -.6, 1.9), 190, "#ffd2a0", 44)
        spot((1.5, -.2, 3.0), (0, -.75, 1.9), 130, "#a9c0ff", 44)
        spot((0, .3, 2.05), (.02, -1, 1.98), 120, "#cfe0ff", 60, .5, .02)
    if ort.griff and (any(s.act == "open" for s in S) or shot.get("event") == "door_opens"):       # was man durch die offene Tür sieht
        ort.schnee = vorplatz(zeit)
    if gruppe:
        drehwinkel = max(-14, min(14, (shot.get("spin") or 0)))
        ziel = gruppe.mitte
        if zeit != "day":                                              # die Gruppe steht hinter dem Licht für die Figuren
            q = ort.anker.matrix_world @ Vector((1.1, -3.0, 0))
            ort.lampen.append(spot((q.x, max(q.y, ort.raum[2] + .1), 3.8), ziel, 330, "#ffdcb4", 58, .8, .4))
        if shot.get("camera") == "group" and S and not guck:           # wer zählt, steht daneben und schaut hin
            for s in S:
                s.platz = ((-gruppe.breite / 2 - .70) * (-1 if (s.nr == 1) != (g.get("view") == 2) else 1), gruppe.vorn - .25 - .5 * (s.nr == 2), (62, -62, 40)[s.nr] * (-1 if g.get("view") == 2 else 1))
                q = ort.anker.matrix_world @ Vector((s.platz[0], s.platz[1], 0))
                x = min(max(q.x, ort.raum[0] - .1), ort.raum[1] + .1)
                if abs(x - q.x) > .15:                                 # kein Platz daneben: davor
                    s.platz = (s.platz[0] + (x - q.x) * (1 if abs(ort.anker.rotation_euler.z) < 1.6 else -1), s.platz[1] - .75, s.platz[2])
                if s.stuhl:
                    s.stuhl.location = (*s.platz[:2], 0)
        elif len(S) == 1 and not guck and g.get("n", 1) <= 3:
            S[0].platz = (-.25, 0, 14)
    if len(S) > 1 and S[0].act == "sit" and ort.sitz:                    # wer dazukommt, steht neben der Sitzbank
        for s in S[1:]:
            s.platz = (1.15 * (-1 if s.nr == 2 else 1) + ort.sitz[0] - ort.anker.location.x, .55, -38 * (-1 if s.nr == 2 else 1))
    if sache and not S:                                                  # Ding allein: auf einem Tisch
        t_ = ort.anker
        cyl(.62, .03, P("#7a4a2c", .45, .15), t_, (0, 0, 1.02))
        cyl(.06, .5, P("#5a3420", .5), t_, (0, 0, .5))
        sache[0].parent, sache[0].location = t_, (0, 0, 1.42)
        sache[0].rotation_euler = (R(-6), 0, 0)
    if not guck and not ort.griff and not any(s.act in ("sit", "sleep", "wake") for s in S):       # je Satz ein anderer Blick in den Raum
        ort.anker.rotation_euler.z += R((drehwinkel if gruppe else shot.get("spin") or 0) * (0 if shot.get("camera") == "group" else 1 if ort.weg == "quer" and ort.drin else .35))
    licht = [(l, l.data.energy) for l in ort.lampen]
    tu, kam = ereignis(shot.get("event", ""), ort, licht), kamera(ort, shot, S, sache, breit, gruppe)
    if ort.riegel:
        ort.riegel.location.x = 0 if any(s.act in ("open", "lock") for s in S) or shot.get("event") == "door_opens" else .22

    def fr(t, D):
        if ort.schnee:
            ort.schnee(t)
        tu(t, D)
        for s in S:
            s.bild(t, D)
        if gruppe:
            gruppe.bild(t, D)
        kam(t, D)
    return fr


def buendeln():
    """Alles Unbewegte wird ein einziges Netz. Das spart je Bild viel Zeit, weil Blender kaum noch etwas abgleichen muss."""
    def frei(o):
        while o:
            if o.get("frei"):
                return True
            o = o.parent
        return False
    bpy.context.view_layer.update()
    dg, bm, M, weg = bpy.context.evaluated_depsgraph_get(), bmesh.new(), [], []
    for o in list(bpy.data.objects):
        if o.type not in ("MESH", "CURVE", "FONT") or frei(o) or o.hide_render or not (o.visible_camera and o.visible_shadow and o.visible_diffuse and o.visible_glossy):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        k = []
        for m in [s.material for s in o.material_slots] or [None]:
            if m not in M:
                M.append(m)
            k.append(M.index(m))
        nr = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", nr)
        me.polygons.foreach_set("material_index", np.array(k, np.int32)[np.minimum(nr, len(k) - 1)])
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        weg.append(o)
    me = bpy.data.meshes.new("starr")
    bm.to_mesh(me)
    bm.free()
    for m in M:
        me.materials.append(m)
    link(bpy.data.objects.new("starr", me))
    for o in weg:
        if o.children:
            o.hide_render = True
        else:
            bpy.data.objects.remove(o)


GERAET = None


def geraet(wunsch):
    """Beste Grafikkarte suchen: OptiX, dann CUDA, HIP, oneAPI, Metal. Ohne passende Karte rechnet der Prozessor."""
    global GERAET
    if GERAET is None:
        GERAET = "CPU"
        if wunsch != "cpu":
            p = bpy.context.preferences.addons["cycles"].preferences
            for art in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
                try:
                    p.compute_device_type = art
                    p.refresh_devices()
                except Exception:                    # noqa: BLE001  Art gibt es in dieser Fassung nicht
                    continue
                if any(d.type == art for d in p.devices):
                    GERAET = art
                    break
    if GERAET != "CPU":
        p = bpy.context.preferences.addons["cycles"].preferences      # neu() setzt die Einstellungen zurück
        p.compute_device_type = GERAET
        p.refresh_devices()
        for d in p.devices:
            d.use = d.type == GERAET
    return GERAET


def einstellen(b, h, proben, wunsch):
    sc = bpy.context.scene
    r, c = sc.render, sc.cycles
    r.engine = "CYCLES"
    c.device = "CPU" if geraet(wunsch) == "CPU" else "GPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.seed = proben, True, .08, 7
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 3, 1, 1, 12
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, False, False
    c.use_denoising = True
    c.denoiser = "OPTIX" if GERAET == "OPTIX" else "OPENIMAGEDENOISE"
    if c.denoiser == "OPENIMAGEDENOISE":
        c.denoising_quality, c.denoising_prefilter = "FAST", "FAST"
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = b, h, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 95


def main(pfad):
    with builtins.open(pfad, encoding="utf-8") as f:
        A = json.load(f)
    global SEITEN
    W_, H_, fps = A["width"], A["height"], A.get("fps", 24)
    SEITEN = W_ / H_
    gesamt = sum(len(A["stills"]) if A.get("stills") else max(1, round(x["dur"] * fps)) for x in A["shots"])
    fertig = 0
    for nr, shot in enumerate(A["shots"]):
        D, ordner = shot["dur"], os.path.join(A["out"], shot["id"])
        n = max(1, round(D * fps))
        soll = [min(n - 1, int(q * n)) for q in A["stills"]] if A.get("stills") else range(n)
        alle = len(soll)
        soll = [i for i in soll if not os.path.exists(os.path.join(ordner, f"{i:04d}.jpg"))]
        fertig += alle - len(soll)
        if not soll:
            continue
        os.makedirs(ordner, exist_ok=True)
        t0 = time.time()
        fr = einstellung(shot, W_ > H_)
        fr(0, D)
        buendeln()
        rund = shot.get("camera") == "peephole"
        seite = round((W_ * H_) ** .5) // 2 * 2
        einstellen(*((seite, seite) if rund else (W_, H_)), A.get("samples", 4), A.get("device", "auto"))
        for i in soll:
            fr(i / fps, D)
            ziel = os.path.join(ordner, f"{i:04d}.jpg")
            bpy.context.scene.render.filepath = ziel[:-4] + "_"            # erst fertig schreiben, dann umbenennen
            bpy.ops.render.render(write_still=True)
            os.replace(ziel[:-4] + "_.jpg", ziel)
            fertig += 1
            print(json.dumps({"step": "render", "pct": round(100 * fertig / gesamt, 2), "shot": nr, "frame": i, "device": GERAET, "sec": round(time.time() - t0, 2)}), flush=True)
            t0 = time.time()


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as e:                       # noqa: BLE001  der Fehler soll im Auftrag lesbar ankommen
        import traceback
        traceback.print_exc()
        print(json.dumps({"step": "error", "error": f"{type(e).__name__}: {e}"}), flush=True)
        sys.exit(1)
