"""Stimmungen und Muender, die jede Figur braucht. Die Zuordnung der 25 Gesichter des Szenenplans steht in cartoon/src/sprite3d.tsx."""

# lid 0 offen .. 1 zu (Paar = links, rechts), tilt > 0 wuetend, < 0 besorgt, brow = (aussen, innen) ueber dem Auge,
# gaze = (rechts, hoch) in Grad, low = Unterlid, pup = klein | gross, mund = Zeile aus MOUTHS
MOODS = {
    "ruhig":    dict(lid=.24, tilt=0, brow=(.04, .06), gaze=(12, 0), mund="ruhig"),
    "froh":     dict(lid=.20, tilt=-4, low=.22, brow=(.08, .12), gaze=(10, 0), mund="froh"),
    "lacht":    dict(lid=.42, tilt=-12, low=.40, brow=(.10, .14), gaze=(6, 0), mund="lacht"),
    "wuetend":  dict(lid=.32, tilt=20, brow=(.10, -.06), gaze=(16, -3), mund="wuetend"),
    "tobt":     dict(lid=.20, tilt=26, low=.18, brow=(.14, -.09), gaze=(8, 0), pup="klein", mund="tobt"),
    "ernst":    dict(lid=.44, tilt=6, brow=(.02, .0), gaze=(12, 0), mund="ernst"),
    "skeptisch": dict(lid=(.52, .30), tilt=6, low=.24, brow=(.02, .01), gaze=(24, 0), mund="ernst"),
    "angst":    dict(lid=.02, tilt=-14, brow=(.05, .17), gaze=(14, 0), pup="klein", mund="angst"),
    "traurig":  dict(lid=.36, tilt=-22, brow=(-.01, .15), gaze=(8, -14), mund="traurig"),
    "schock":   dict(lid=0, tilt=0, brow=(.17, .20), gaze=(8, 0), pup="klein", mund="schock"),
    "frech":    dict(lid=(.40, .22), tilt=8, low=.20, brow=(.04, .03), gaze=(22, 2), mund="froh"),
    "muede":    dict(lid=.60, tilt=-14, low=.12, brow=(.0, .08), gaze=(4, -10), mund="ernst"),
}

# je Mund drei Stufen: Ruhe, halb offen, offen = (Oberkiefer hoch, Unterkiefer runter, Biegung; > 0 lacht)
MOUTHS = {
    "ruhig":   ((1, 1, .25), (7, 11, .2), (13, 22, .15)),
    "froh":    ((4, 7, .75), (9, 15, .7), (15, 25, .6)),
    "lacht":   ((15, 24, .7), (18, 28, .7), (21, 33, .6)),
    "wuetend": ((1, 2, -.45), (8, 14, -.4), (17, 26, -.3)),
    "tobt":    ((18, 27, -.3), (20, 31, -.3), (24, 36, -.2)),
    "ernst":   ((1, 1, -.15), (6, 10, -.1), (11, 20, -.1)),
    "angst":   ((5, 9, -.55), (9, 15, -.45), (15, 25, -.35)),
    "traurig": ((2, 3, -.75), (7, 12, -.65), (13, 23, -.5)),
    "schock":  ((15, 26, 0), (18, 29, 0), (22, 34, 0)),
}
