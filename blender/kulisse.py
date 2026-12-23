"""Rechnet Kulissen, Theken und Gegenstaende eines Stils.
Aufruf: python kulisse.py --stil puppen --out ../cartoon/public/puppen [--nur raum/|ding/|theke/] [--scale .5]"""
import argparse
import importlib

import teile
import weltraum
from bau import *  # noqa: F401,F403
from dinge import DINGE
from raeume import H, RAEUME, W, Z0, fang
from teile import Atlas, clear, studio

STILE = ("puppen", "sachen", "comic3d")


def licht():
    """Raumlicht: grosse Flaeche links oben, kuehles Fuelllicht, Lichtfleck an der Wand."""
    area((-4.5, -7, 8), (0, .5, 2.2), 3.5, 1500, "#fff0dc")
    area((6, -6, 4), (0, .5, 2), 4, 520, "#c9dcff")
    area((0, -9, 2.5), (0, 0, 2.2), 6, 420, "#ffffff")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--stil", choices=STILE, required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--neu", action="store_true")
    a.add_argument("--nur", default="")
    a = a.parse_args()
    stil = importlib.import_module(a.stil)
    A = Atlas(a.out, a.scale, a.neu, a.nur)
    teile.ENGINE = getattr(stil, "ENGINE", teile.ENGINE)
    eigen, nach = getattr(stil, "szene", None), getattr(stil, "nach", lambda s: None)

    def raum():
        if eigen:
            eigen()
        else:
            studio(power=0, amb=.5)
            licht()
    for n, bau in {**RAEUME, **weltraum.RAEUME}.items():
        if A.todo("raum/" + n):
            raum()
            S = stil.stoff()
            bau(S)
            nach(.035)
            if not eigen and n != "space":   # dort steht hinten der Sternenhimmel
                fang(S)
            A.shoot("raum/" + n, (-W / 2, Z0, W / 2, Z0 + H), (0, 0), 200, crop=False)
    for n, bau in getattr(stil, "THEKEN", {}).items():
        if A.todo("theke/" + n):
            raum()
            bau(stil.stoff())
            A.shoot("theke/" + n, (-W / 2, -2.4, W / 2, .8), (0, 0), 200)
    (eigen or studio)()
    for n, bau in {**DINGE, **weltraum.DINGE}.items():
        if A.todo("ding/" + n):
            clear()
            bau(stil.stoff())
            nach(.02)
            A.shoot("ding/" + n, (-.85, -.85, .85, .85), (0, 0), 440)


if __name__ == "__main__":
    main()
