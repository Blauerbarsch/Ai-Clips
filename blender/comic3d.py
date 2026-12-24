"""Kulissen und Gegenstaende im Comic-Look: Farbflaechen, harte Schatten, Tuschelinie."""
from bau import *  # noqa: F401,F403
from leute import Comic, flach, toon

ENGINE = "BLENDER_EEVEE"
_haut = Comic()


def szene():
    _haut.szene()


def stoff():
    _haut.neu()
    cache = {}

    def S(color, art="matt"):
        k = (color, art)
        if k not in cache:
            cache[k] = flach(color) if art == "licht" and color else toon(color, spec=1.1 if art in ("glanz", "metall") else 0, dots=art == "stoff")
        return cache[k]
    return S


def nach(staerke=.03):
    """Tuschelinie um alles. Kurven und Schrift werden dafuer erst zu Netzen."""
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(bpy.data.objects):
        if o.type in ("CURVE", "FONT"):
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            n = link(bpy.data.objects.new("netz", me), o.parent)
            n.matrix_basis = o.matrix_basis.copy()
            q = n.modifiers.new("w", "WELD")
            q.merge_threshold = .0005
            bpy.data.objects.remove(o)
            _haut.linie(n, staerke * .7)
        elif o.type == "MESH" and max(o.dimensions) > .08:
            _haut.linie(o, staerke)
