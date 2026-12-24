"""Materialien: matte Knete mit Fingerabdrücken, glänzende Augen, Leuchtflächen."""
import bpy

from sculpt import rgb


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def clay(name="Knete", rough=0.52, sss=0.12, print_scale=3.6, ridge=330.0, prints=0.5, bump=0.6, vary=0.0):
    """Knete. Farbe kommt vom Netz ("Col"). prints = Stärke der Fingerabdrücke,
    print_scale = Abdrücke pro Einheit, vary = Farbabweichung je Objekt."""
    m, N, L, bsdf = _new(name)

    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math(op, a, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def noise(scale, detail=2.0, rough_=0.5):
        n = node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough_
        L.new(co, n.inputs["Vector"])
        return n.outputs[0]

    co = node("ShaderNodeTexCoord").outputs["Object"]
    # Fingerabdrücke: um zufällige Punkte liegen gebogene Rillen, weich ausgeblendet
    vor = node("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = print_scale
    warp = node("ShaderNodeTexNoise")                                 # verzerrt, damit keine Zielscheiben entstehen
    warp.inputs["Scale"].default_value = 2.2
    L.new(co, warp.inputs["Vector"])
    mix = node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    L.new(warp.outputs["Color"], mix.inputs[0])
    mix.inputs[1].default_value = (.55, .55, .55)
    L.new(co, mix.inputs[2])
    squash = node("ShaderNodeVectorMath", operation="MULTIPLY")
    L.new(mix.outputs[0], squash.inputs[0])
    squash.inputs[1].default_value = (1.0, .7, .62)
    L.new(squash.outputs[0], vor.inputs["Vector"])
    dist = vor.outputs["Distance"]
    sep = node("ShaderNodeSeparateColor")
    L.new(vor.outputs["Color"], sep.inputs[0])
    wob = math("MULTIPLY", noise(5.0, 2.0), 16.0)
    phase = math("ADD", math("MULTIPLY", dist, ridge / print_scale), wob)
    ridges = math("SINE", phase)
    mask = math("MULTIPLY", math("SMOOTH_MIN", math("SUBTRACT", 0.62, dist), 0.25, 0.1, clamp=True), 4.0, clamp=True)
    mask = math("MULTIPLY", mask, math("MULTIPLY", math("SUBTRACT", noise(3.1, 1.0), 0.42), 6.0, clamp=True))
    height = math("MULTIPLY", math("MULTIPLY", ridges, mask), prints * 0.10)
    height = math("ADD", height, math("MULTIPLY", noise(16, 3), 0.55))
    height = math("ADD", height, math("MULTIPLY", noise(75, 3, 0.6), 0.14))
    b = node("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.022
    L.new(height, b.inputs["Height"])
    L.new(b.outputs[0], bsdf.inputs["Normal"])
    # Farbe: leicht ungleichmäßig durchgeknetet
    at = node("ShaderNodeAttribute", attribute_name="Col")
    hsv = node("ShaderNodeHueSaturation")
    val = math("ADD", 0.86, math("MULTIPLY", noise(5, 4, 0.6), 0.28))
    if vary:
        rnd = node("ShaderNodeObjectInfo").outputs["Random"]
        val = math("ADD", val, math("MULTIPLY", math("SUBTRACT", rnd, 0.5), vary))
        L.new(math("ADD", 0.5, math("MULTIPLY", math("SUBTRACT", rnd, 0.5), vary * 0.08)), hsv.inputs["Hue"])
    L.new(val, hsv.inputs["Value"])
    L.new(at.outputs["Color"], hsv.inputs["Color"])
    L.new(hsv.outputs[0], bsdf.inputs["Base Color"])
    L.new(math("ADD", rough - 0.1, math("MULTIPLY", noise(22, 2), 0.2)), bsdf.inputs["Roughness"])
    bsdf.inputs["Subsurface Weight"].default_value = sss
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
    bsdf.inputs["Subsurface Scale"].default_value = 0.05
    bsdf.inputs["Coat Weight"].default_value = 0.12
    bsdf.inputs["Coat Roughness"].default_value = 0.35
    return m


def eye(iris="#4a8f5a"):
    """Augapfel, Blick entlang lokaler -y-Achse."""
    m, N, L, bsdf = _new("Auge")
    co = N.new("ShaderNodeTexCoord")
    nv = N.new("ShaderNodeVectorMath")
    nv.operation = "NORMALIZE"
    L.new(co.outputs["Object"], nv.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(nv.outputs[0], sep.inputs[0])
    neg = N.new("ShaderNodeMath")
    neg.operation = "MULTIPLY"
    neg.inputs[1].default_value = -1
    L.new(sep.outputs["Y"], neg.inputs[0])
    r = N.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*rgb("#f6f0e4"), 1)
    e[1].position, e[1].color = 1.0, (0.004, 0.003, 0.003, 1)
    dark = rgb(iris) * 0.25
    for pos, c in ((0.838, rgb("#f6f0e4")), (0.846, dark), (0.872, rgb(iris)), (0.935, rgb(iris) * 0.7), (0.945, (0.004, 0.003, 0.003))):
        x = e.new(pos)
        x.color = (*c, 1)
    L.new(neg.outputs[0], r.inputs[0])
    L.new(r.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    return m


def glow(color, strength):
    m, N, L, bsdf = _new("Licht")
    bsdf.inputs["Emission Color"].default_value = (*rgb(color), 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Base Color"].default_value = (*rgb(color), 1)
    return m
