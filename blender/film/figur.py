"""Figuren, Licht und Kamera für den Stil „Film“: Jede Figur ist eine Gelenkkette, deren Haltung je Bild gesetzt wird.

Aussehen und Körperteile kommen aus blender/stadt.py. Hände erreichen Ziele in der Szene über reach() (Zweigelenk)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from bau import *
from sachen import MUND
import stadt
from stadt import hand, oberarm, unterarm, schenkel, wade
R = np.radians
_M = {}
def P(col, rough=.6, coat=.0, **k):
    key = (col, rough, coat, str(k))
    if key not in _M: _M[key] = mat("p", col, rough, coat=coat, coatr=.2, **k)
    return _M[key]
stadt.P = lambda c, r=.5, coat=.08: P(c, max(r, .5), min(coat, .08))

def smooth(u): u = min(max(u, 0), 1); return u*u*(3-2*u)
def ease(u, k):
    u = min(max(u, 0), 1)
    if k == "lin": return u
    if k == "back": c = 1.9; return 1+(c+1)*(u-1)**3+c*(u-1)**2
    if k == "out": return 1-(1-u)**3
    if k == "in": return u**3
    return smooth(u)
def track(keys, t):
    """keys: [(t, wert, ease)], wert Zahl oder Tupel"""
    if t <= keys[0][0]: return np.array(keys[0][1], float)
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = ease((t-a[0])/(b[0]-a[0]), b[2] if len(b) > 2 else "")
            return np.array(a[1], float)*(1-u)+np.array(b[1], float)*u
    return np.array(keys[-1][1], float)
def wob(t, seed, f=1.0):
    return (math.sin(t*2.1*f+seed)+.6*math.sin(t*3.7*f+seed*2.3)+.3*math.sin(t*7.9*f+seed*5.1))/1.9
def eu(e, x=0, y=0, z=0): e.rotation_euler = (R(x), R(y), R(z))

REST = dict(hipx=0, hipy=0, hipz=0, tx=0, ty=0, tz=0, hx=0, hy=0, hz=0,
            aLx=-4, aLo=8, aLt=0, eL=-14, aRx=-4, aRo=8, aRt=0, eR=-14, lL=0, kL=0, lR=0, kR=0, lLo=2, lRo=2,
            gx=0, gz=0, lid=.12, low=0, tilt=0, bo=.05, bi=.07, zu=0)
NECK, HIP = 1.85, .93

class Fig:
    """Ganze Figur als Gelenkkette, jede Zahl laesst sich ueber die Zeit bewegen."""
    def __init__(s, f, loc=(0, 0, 0), turn=0, scale=1, frisur=None, mouths=("ruhig0", "ruhig1", "ruhig2"), parent=None):
        s.f = f; s.scale = scale; s.root = empty(loc, (0, 0, turn), parent, scale); s.root["frei"] = 1
        s.hip = empty((0, 0, HIP), (0, 0, 0), s.root)
        s.tor = empty((0, 0, 0), (0, 0, 0), s.hip)
        up = empty((0, 0, NECK-HIP), (0, 0, 0), s.tor)
        stadt.rumpf(f, up)
        s.neck = empty((0, 0, 0), (0, 0, 0), up)
        s.A, s.E, s.H, s.L, s.K = {}, {}, {}, {}, {}
        for n, x in (("L", -1), ("R", 1)):       # L = im Bild links, wenn die Figur zur Kamera schaut
            a = empty((x*.51, 0, -.19), (0, 0, 0), up); a.rotation_mode = "QUATERNION"; oberarm(f, a)
            e = empty((0, 0, -stadt.ARM), (0, 0, 0), a); unterarm(f, e)
            s.H[n] = {}
            for k in ("offen", "faust", "zeigen"):
                h = empty((0, 0, 0), (0, 0, 0), e); hand(f, k, h)
                if x < 0: h.scale = (-1, 1, 1)
                s.H[n][k] = h
            l = empty((x*.20, 0, 0), (0, 0, 0), s.hip); schenkel(f, l)
            k_ = empty((0, 0, -stadt.THIGH), (0, 0, 0), l); wade(f, k_)
            s.A[n], s.E[n], s.L[n], s.K[n] = a, e, l, k_
            s.hand(n, "offen")
        s.up = up; s.kopf(mouths, frisur); s.p = dict(REST); s.ik = {}
        s.set({}, 0)
    def hand(s, n, k):
        for kk, h in s.H[n].items():
            for c in h.children_recursive: c.hide_render = kk != k
    def kopf(s, mouths, frisur):
        f, skin = s.f, s.f["skin"]; H = P(skin, .5, sss=.08)
        cyl(.14, .1, H, s.neck, (0, 0, -.02))
        k = s.k = empty((0, 0, .46), (0, 0, 0), s.neck)
        box((.46, .40, .41), H, k, bev=.2, seg=8)
        Y = -.40; s.eye, s.lids, s.brow, s.shut = [], [], [], []
        for i, x in enumerate((-1, 1)):
            if f.get("ohren", 1): box((.05, .09, .1), H, k, (x*.47, .02, -.02), bev=.045)
            p = (x*.19, Y+.06, .05); er = .15
            fl = empty(p, (0, 0, 0), k); fl.scale = (1, .82, 1.14)
            e = sphere(er, eyemat(f.get("iris", "#6a3d1e"), pup=.93, ir=.80), fl)
            sphere(.021, P("#ffffff", .3, emit=2.5), e, (.045, -er*.955, .05), s=(1, .4, 1))
            LM = P(mix2(skin, "#b8583c", .22), .55); ls = []
            for lower in (False, True):
                l = lid(er*1.06, 0, LM, fl, (0, 0, 0), 0, lower); ls.append(l)
            s.eye.append(e); s.lids.append(ls)
            b = empty((x*.21, Y-.055, .27), (0, 0, 0), k)
            wire([(-.15, .025, -.02), (-.05, -.015, .012), (.05, -.015, .012), (.15, .025, -.02)], .034, P(mix2(f["hair"], "#1a1020", .3), .7), b); s.brow.append(b)
            z = wire([(p[0]+t*.13, Y-.035, .02-.05*(1-t*t)) for t in np.linspace(-1, 1, 9)], .02, P("#2a1410"), k); s.shut.append(z)
            sphere(.07, P(mix2(skin, "#ff5a5a", .35), .7), k, (x*.32, Y+.035, -.14), s=(1, .3, .72))
        sphere(.05, P(mix2(skin, "#ff6a4a", .25), .5), k, (0, Y-.025, -.055), s=(1.1, 1, .85))
        s.m = {}
        for name in mouths:
            w, h, be = MUND[name[:-1]][int(name[-1])]; w, h, be = w*.9, h*.85, be*.8
            r = empty((0, 0, 0), (0, 0, 0), k)
            if h > .025: mouth(r, (0, Y-.012, -.225-max(0, h-.08)*.4), w, h, be, P(mix2(skin, "#a03a30", .45), .5), lipr=.013, teeth=h > .045)
            else: wire([(x, Y-.012+abs(x)*.05, -.215+be*x*x) for x in np.linspace(-w, w, 7)], .016, P("#5a1f1a"), r)
            s.m[name] = r
        s.mouth(mouths[0])
        (frisur or (lambda k, f: stadt.haare(k, f)))(k, f)
    def mouth(s, n):
        for k, r in s.m.items():
            for c in r.children_recursive: c.hide_render = k != n
    def set(s, pose, t, life=1, seed=0):
        """pose: Abweichungen von REST. life = Atmen und kleines Schwanken."""
        q = dict(REST); q.update(pose); s.p = q
        br = math.sin(t*2.6+seed)*life
        s.hip.location = (q["hipx"], q["hipy"], HIP+q["hipz"])
        eu(s.tor, q["tx"]+br*.9, q["ty"]+wob(t, seed+1, .5)*life*.8, q["tz"])
        eu(s.neck, q["hx"]+br*.7+wob(t, seed+3, .7)*life*1.1, q["hy"]+wob(t, seed+2, .6)*life*1.3, q["hz"]+wob(t, seed+7, .5)*life*1.5)
        for n, x in (("L", -1), ("R", 1)):
            a = Euler((R(q["a%sx" % n]+br*1.2), R(-x*(q["a%so" % n]+br*.8)), R(-x*q["a%st" % n])), "XYZ").to_quaternion(); e = q["e"+n]
            s.A[n].rotation_quaternion = a; eu(s.E[n], e)
            eu(s.L[n], q["l"+n], -x*q["l%so" % n]); eu(s.K[n], q["k"+n])
        zu = q["zu"] > .8
        for i, x in enumerate((-1, 1)):
            eu(s.eye[i], -q["gz"], 0, q["gx"])
            close = q["lid"]+(1-q["lid"])*min(q["zu"]*1.25, 1)*.92
            for l, lower, c in ((s.lids[i][0], False, close), (s.lids[i][1], True, q["low"])):
                a = np.radians(-62+c*100) if not lower else np.radians(180+62-c*100)
                l.rotation_euler = (Matrix.Rotation(R(-x*q["tilt"] if not lower else 0), 3, "Y") @ Matrix.Rotation(a, 3, "X")).to_euler()
                l.hide_render = zu or (lower and q["low"] < .03)
                for c_ in l.children: c_.hide_render = zu
            s.eye[i].hide_render = zu
            for c_ in s.eye[i].children: c_.hide_render = zu
            s.shut[i].hide_render = not zu
            b = s.brow[i]; b.location.z = .24+(q["bo"]+q["bi"])*.5
            b.rotation_euler = (0, math.atan2((q["bi"]-q["bo"])*x, .28)*1.0, 0)
    def reach(s, n, ziel, w=1.0, roll=0):
        """Hand n an einen Punkt der Szene fuehren (Zweigelenk), w blendet mit der gesetzten Haltung."""
        if w <= 0: return
        bpy.context.view_layer.update()
        d = s.up.matrix_world.inverted() @ Vector(ziel) - s.A[n].location
        l1, l2 = stadt.ARM, .45
        L = min(max(d.length, .2), l1+l2-.01)
        th = math.acos(max(-1, min(1, (L*L-l1*l1-l2*l2)/(2*l1*l2)))); be = math.atan2(l2*math.sin(th), l1+l2*math.cos(th))
        z = -d.normalized(); X = Vector((1, 0, 0)); X = (X-z*X.dot(z)).normalized(); Y = z.cross(X)
        M = Matrix((X, Y, z)).transposed()
        x = -1 if n == "L" else 1
        q = (M @ Matrix.Rotation(R(x*-roll), 3, "Z") @ Matrix.Rotation(be, 3, "X")).to_quaternion() if not roll else \
            (Matrix.Rotation(R(x*roll), 3, d.normalized()) @ M @ Matrix.Rotation(be, 3, "X")).to_quaternion()
        s.A[n].rotation_quaternion = s.A[n].rotation_quaternion.slerp(q, w)
        s.E[n].rotation_euler.x = s.E[n].rotation_euler.x*(1-w)-th*w
    def walk(s, ph, amp=1.0):
        """Schritt: ph laeuft um 1 je Doppelschritt."""
        a = 2*math.pi*ph; sn, cs = math.sin(a), math.cos(a)
        return dict(lL=-24*sn*amp, lR=24*sn*amp, kL=max(0, cs)*42*amp+4, kR=max(0, -cs)*42*amp+4, hipz=-.02-.035*abs(sn)*amp+.02,
                    aLx=22*sn*amp-6, aRx=-22*sn*amp-6, eL=-24, eR=-24, ty=2.5*cs*amp, tz=5*sn*amp, hz=-4*sn*amp, tx=-3)

def strands(k, col, locks, r=.10, rough=.55):
    m = P(col, rough, .04); m2 = P(mix2(col, "#ffffff", .10), rough, .04)
    for i, l in enumerate(locks):
        pts, rr = l if isinstance(l, tuple) and isinstance(l[1], float) else (l, r)
        n = len(pts); wire(pts, rr, m if i % 3 else m2, k, taper=[.75, 1.05, 1, .8, .5, .12][:n-1]+[.06] if n < 6 else [.75, 1.05, 1, .85, .55, .06])

def wuschel(k, f):
    rng = np.random.default_rng(4); D = P(f["hair"], .6, .1)
    box((.475, .405, .17), D, k, (0, .035, .33), bev=.15); box((.475, .19, .36), D, k, (0, .25, .10), bev=.14)
    L = []
    for i in range(46):
        a = rng.uniform(0, 2*np.pi); h = rng.uniform(.0, 1)
        x0, y0 = .30*np.cos(a)*h**.5, .27*np.sin(a)*h**.5
        d = np.array((np.cos(a), np.sin(a))); o = .26+rng.uniform(0, .10)
        up = rng.uniform(.05, .13)
        L.append(([(x0, y0, .47), (x0+d[0]*o*.4, y0+d[1]*o*.4, .52+up), (x0+d[0]*o*.8, y0+d[1]*o*.8, .47+up*.6), (x0+d[0]*o*1.15, y0+d[1]*o*1.05, .36+up*.3)], .085))
    for i, x in enumerate((-.40, -.28, -.15, -.02, .11, .24, .38)):   # Pony
        s = (.05, -.04, .06, -.05, .05, -.03, -.05)[i]
        L.append(([(x*.7, -.22, .50), (x*.95, -.40, .46), (x+s*.6, -.455, .36), (x+s*1.6, -.45, .235-.03*(i % 2))], .078))
    for x in (-1, 1):
        for y in (-.18, 0, .18): L.append(([(x*.40, y, .40), (x*.50, y-.02, .28), (x*.52, y-.05, .12), (x*.49, y-.08, -.02)], .08))
    strands(k, f["hair"], L)

def langhaar(k, f):
    D = P(f["hair"], .55, .15)
    box((.485, .41, .17), D, k, (0, .045, .345), bev=.15); box((.47, .17, .62), D, k, (0, .29, -.10), bev=.14)
    L = []
    for i in range(15):
        a = np.pi*(i/14); x, y = .47*np.cos(a), .06+.36*np.sin(a)
        L.append(([(x*.5, y*.5, .52), (x*.98, y, .40), (x*1.1, y*1.08, .08), (x*1.12, y*1.12, -.28), (x*1.02+.03*math.sin(i*3), y*1.1, -.58), (x*.95+.05*math.sin(i*5), y*1.05, -.80-.05*(i % 3))], .115))
    for x in (-1, 1):
        L.append(([(x*.02, -.18, .53), (x*.20, -.40, .47), (x*.38, -.44, .33), (x*.485, -.36, .10), (x*.50, -.28, -.18), (x*.47, -.27, -.46)], .095))
        L.append(([(x*.02, -.05, .54), (x*.26, -.30, .50), (x*.45, -.34, .34), (x*.53, -.22, .06), (x*.54, -.14, -.26), (x*.50, -.12, -.60)], .105))
    strands(k, f["hair"], L, rough=.72)

HAUT = {"light": "#f0b98f", "pale": "#f6d3bb", "tan": "#c98658", "brown": "#9a603c", "dark": "#70442c"}
HAAR = {"black": "#20191f", "brown": "#5a3420", "blond": "#e0a83a", "red": "#b8482a", "gray": "#c9c4d0", "white": "#ece8f0", "blue": "#3f6fd0", "pink": "#ff6fae"}
FARBE = {"red": "#c9403e", "blue": "#3f7fd0", "green": "#4f9a58", "yellow": "#e8b030", "orange": "#e07a32", "purple": "#8458c8", "pink": "#e878a4",
         "white": "#e8e4dc", "gray": "#7f8596", "black": "#30323e", "brown": "#7e5638", "teal": "#2f9a98"}
IRIS = ("#6a3d1e", "#3a5a8a", "#3f7a5a", "#4a3020", "#5a6a7a")
GROESSE = {"boy": .80, "girl": .78, "man": 1.0, "woman": .95, "oldman": .93, "oldwoman": .88, "shadow": 1.12, "mannequin": .97, "doll": .62}
ZOTTEL = {"messy": wuschel, "long": langhaar}
SCHNITT = {"short": "kurz", "bun": "dutt", "braids": "zopf", "bald": "glatze", "curly": "locken", "cap": "kappe", "scarf": "tuch", "mohawk": "irokese", "spiky": "zacken"}

def puppenfigur(kind, look, loc, turn, parent, mouths):
    """Lebendig gewordene Puppen: die Schaufensterpuppe hat kein Gesicht und sichtbare Gelenke, die Stoffpuppe Knopfaugen und einen Mund aus Garn."""
    steif, top = kind == "mannequin", FARBE.get(look.get("color"), "#c9403e")
    haut = "#efe7da" if steif else "#e8d2b0"
    f = dict(skin=haut, hair="#8a4a24", frisur="glatze", top=top, hose=haut if steif else mix2(top, "#000000", .25), schuh=haut if steif else "#5a3a2a", ohren=0)
    g = Fig(f, loc, turn, GROESSE[kind], lambda k, f: None, mouths, parent)
    bpy.context.view_layer.update()
    kopf = max((c for c in g.k.children if c.type == "MESH"), key=lambda c: c.dimensions.length)
    for c in g.k.children:
        if c != kopf: c.scale = (1e-4,) * 3
    if steif:
        kopf.scale = (.84, .88, 1.12)
        G = P("#b9ad9c", .45)
        box((.075, .06, .10), P(haut, .45), g.k, (0, -.36, -.03), bev=.05)                        # nur die Andeutung einer Nase
        for x in (-1, 1): sphere(.10, P("#cfc4b4", .5), g.k, (x * .16, -.335, .07), s=(1, .22, .72))   # leere Augenhöhlen
        for n in "LR":
            for e, r in ((g.A[n], .135), (g.E[n], .115), (g.K[n], .14)): sphere(r, G, e, (0, 0, 0))
    else:
        for x in (-1, 1):
            cyl(.095, .02, P("#15151c", .3, .5), g.k, (x * .19, -.405, .06), (90, 0, 0), bev=.01)
            for a in (-1, 1): sphere(.014, P("#e8e4dc"), g.k, (x * .19 + a * .028, -.43, .06 + a * .028))
            for i in range(4): box((.07, .07, .34), P("#8a4a24", .95), g.k, (x * (.43 + .02 * (i % 2)), -.12 + .13 * i, .05), (0, -x * 8, 0), bev=.065)
        wire([(-.20, -.40, -.17), (-.07, -.42, -.23), (.07, -.42, -.23), (.20, -.40, -.17)], .016, P("#5a1f1a"), g.k)
        for x in (-.13, -.045, .045, .13): box((.007, .008, .035), P("#5a1f1a"), g.k, (x, -.425, -.215), bev=0)
        box((.48, .42, .13), P("#8a4a24", .95), g.k, (0, .03, .36), bev=.12)
    return g

def figur(look, loc, turn, parent, mouths, nr=0):
    """look = Aussehen aus dem Szenenplan (kind, hair, hair_color, skin, color)."""
    kind = look.get("kind", "man")
    if kind == "shadow":         # die Gestalt im Dunkeln: ganz schwarz, nur die Augen leuchten
        f = dict(skin="#0b0c12", hair="#07070b", frisur="glatze", top="#0b0c12", hose="#0b0c12", schuh="#0b0c12", iris="#fff4d0", ohren=0)
        g = Fig(f, loc, turn, GROESSE[kind], lambda k, f: None, mouths, parent)
        bpy.context.view_layer.update()
        kopf = max((c for c in g.k.children if c.type == "MESH"), key=lambda c: c.dimensions.length)
        for c in g.k.children:                      # kein Gesicht
            if c != kopf: c.scale = (1e-4,) * 3
        for c in g.root.children_recursive:         # auch die Sohlen
            if c.type == "MESH": c.data.materials.clear(); c.data.materials.append(P("#0b0c12", .6))
        for x in (-1, 1):
            sphere(.075, mat("glut", "#f4f8ff", .5, emit=6), g.k, (x * .18, -.385, .05), s=(1, .3, 1.25))
        return g
    if kind in ("mannequin", "doll"): return puppenfigur(kind, look, loc, turn, parent, mouths)
    top = FARBE.get(look.get("color"), "#3f7fd0"); schnitt = look.get("hair", "short")
    f = dict(skin=HAUT.get(look.get("skin"), HAUT["light"]), hair=HAAR.get(look.get("hair_color"), HAAR["brown"]), frisur=SCHNITT.get(schnitt, "kurz"), top=top,
             hose=("#37405a", "#3a3f5c", "#4a4a55", "#2f4f6a")[nr % 4], schuh=("#e9e4da", "#6a4a3a", "#33344a", "#e9e4da")[nr % 4], iris=IRIS[nr % 5], kappe=top, ohren=schnitt not in ("long", "scarf", "curly"))
    if look.get("stripes"): f["top2"] = mix2(top, "#ffffff", .75)
    return Fig(f, loc, turn, GROESSE.get(kind, 1), ZOTTEL.get(schnitt), mouths, parent)

def spot(loc, ziel, power, color, deg=50, blend=.6, r=.15):
    l = bpy.data.lights.new("s", "SPOT"); l.energy = power; l.color = rgb(color); l.spot_size = R(deg); l.spot_blend = blend; l.shadow_soft_size = r
    o = link(bpy.data.objects.new("s", l), None, loc); o.rotation_euler = (Vector(ziel)-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def punkt(loc, power, color, r=.12):
    l = bpy.data.lights.new("p", "POINT"); l.energy = power; l.color = rgb(color); l.shadow_soft_size = r
    return link(bpy.data.objects.new("p", l), None, loc)

class Cam:
    def __init__(s, lens=35, f=None):
        c = bpy.data.cameras.new("K"); c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.lens = lens; c.clip_start = .02; c.clip_end = 200
        s.c = c; s.o = link(bpy.data.objects.new("K", c), None); bpy.context.scene.camera = s.o
        if f: c.dof.use_dof = True; c.dof.aperture_fstop = f
    def at(s, loc, ziel, roll=0, t=0, hand=.006, focus=None, lens=None):
        loc = Vector(loc)+Vector((wob(t, 1, .5), wob(t, 5, .5), wob(t, 9, .5)))*hand
        s.o.location = loc; d = Vector(ziel)-loc
        s.o.rotation_euler = (d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), R(roll))).to_euler()
        if lens: s.c.lens = lens
        if s.c.dof.use_dof: s.c.dof.focus_distance = (Vector(focus)-loc).length if focus is not None else d.length

def neu(amb="#18233f", s=.5):
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear(); stadt._M.clear()
    bpy.context.scene.view_settings.view_transform = "AgX"
    try: bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception as e: print(e)
    world(amb, s); return bpy.context.scene
