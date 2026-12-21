#!/usr/bin/env python3
"""Blender kit: build a believable still life for an ad, without a photo or an image generator.

Runs INSIDE Blender (tested on 5.3), from a scene file you write:
  import sys; sys.path.insert(0, r"<SKILL>/scripts")
  from blender_kit import *
  start()
  box("table", (-4,4), (-3,3), (-.2,0), mat("oak", (.35,.2,.1), .5))
  lathe("cup", CUP, mat("glaze", (.8,.2,.1), .15), at=(0,0,0))      # any round object from a profile
  aim((-4,-3,5), (0,0,1), 3, 500, (1,.9,.8))                        # a lamp at one point that looks at another
  for name, w, h, unit, x, y in (("feed",1080,1350,190,700,1180), ("story",1080,1920,190,700,1330)):
      spot = frame(w, h, unit, x, y)                                # the cup stands on pixel x, y of each format
      print(name, spot((0,-.6,.9)))                                 # where a point of the scene lands: live type goes there
      shoot(w, h, f"designs/plate-{name}.png")
Run:  "<blender.exe>" -b --factory-startup -P designs/scene.py
Windows path: C:/Program Files/Blender Foundation/Blender <version>/blender.exe

Units: think of 1 unit as ~5 cm. x = right, y = away from the camera, z = up; objects stand on z = 0.
Blender's lens maths reads units as metres, so depth of field is 20x too weak for that 5 cm scale: to blur a
foreground pole or far city lights into discs use fstop .3-.5 (focus on the subject's distance).
Draft at half size with samples=48 first (seconds on a GPU). Set type in Photoshop or HTML, not in 3D: on flat things
(a card, a page, a wall) render them blank and white and multiply the render over live type. On curved things render a
label PNG and wrap it with label(), or lay printed paper with paper().
Metal and glass only show what is around them: in an empty scene they melt into the wall. Add a dark and a
light card (a thin box out of frame on each side) so their edges get a line.
A flat object seen from above or a wall panel: lay it on z = 0 and use camera(tilt=90, height=0); lathes then face you.
Carousel panorama: 6 units per slide, camera(width=6*slides, distance=170) so objects at the ends don't lean.
A lathe profile with few points renders as facets: pass it through rounded() and add a crisp foot by hand.
Nothing real has one flat colour: mottle() blends a second one in (damp clay, worn paint, plaster), bump() roughens it.
Glowing parts: AgX bleaches strong emission to pastel, so keep Emission_Strength under 1 over a dark base colour.
Brushed metal: noise stretched about 1:130 into bump and roughness.
"""
import math
import os
import sys

try:
    import bmesh
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
except ImportError:
    print(__doc__)
    raise SystemExit(0 if {"-h", "--help"} & set(sys.argv) else 2)

CUP = [(0, 0), (.45, 0), (.5, .04), (.62, 1.1), (.6, 1.12), (.57, 1.1), (.46, .1), (0, .09)]


def start():
    """Empty the scene. Call first."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, colour, rough=.5, **inputs):
    """Material. colour is linear RGB 0-1; extra inputs by name with _ for spaces, e.g. Metallic=1, Coat_Weight=.5."""
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    p = _bsdf(m)
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Roughness"].default_value = rough
    for k, v in inputs.items():
        p.inputs[k.replace("_", " ")].default_value = v
    return m


def glass(name="glass", tint=(1, 1, 1), rough=0.0, ior=1.5):
    """Clear glass. Give vessels real wall thickness (outer + inner profile) or it looks like a bubble."""
    return mat(name, tint, rough, Transmission_Weight=1, IOR=ior)


def bump(m, scale=15, strength=.4, distance=.03, detail=6):
    """Uneven surface (cloth, sponge, plaster, skin of fruit). Nothing real is perfectly smooth."""
    t = m.node_tree
    n, b, c = (t.nodes.new(x) for x in ("ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeTexCoord"))
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    t.links.new(c.outputs["Object"], n.inputs["Vector"])
    t.links.new(n.outputs[0], b.inputs["Height"])
    t.links.new(b.outputs[0], _bsdf(m).inputs["Normal"])
    return m


def mottle(m, colour, scale=1, amount=.5, soft=.15, rough=None):
    """Blend a second colour into a material in patches: amount of it from 0 to 1, soft = how blurred the edges are;
    rough gives the patches their own roughness (wet, polished or worn places)."""
    t, p = m.node_tree, _bsdf(m)
    c, n, r = (t.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 6
    r.interpolation_type, edge = "SMOOTHSTEP", .72 - .44 * amount  # noise lies between about .28 and .72
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = edge - soft / 2, edge + soft / 2
    t.links.new(c.outputs["Object"], n.inputs["Vector"])
    t.links.new(n.outputs[0], r.inputs["Value"])

    def blend(target, a, b):
        ramp = t.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = a, b
        t.links.new(r.outputs[0], ramp.inputs[0])
        t.links.new(ramp.outputs[0], p.inputs[target])
    blend("Base Color", tuple(p.inputs["Base Color"].default_value), (*colour, 1))
    if rough is not None:
        blend("Roughness", (p.inputs["Roughness"].default_value,) * 3 + (1,), (rough,) * 3 + (1,))
    return m


def mesh(name, verts, faces, m, smooth=False, bevel=0):
    """Object from raw vertices and faces."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me)
    b.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if smooth:
        for f in me.polygons:
            f.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 5, "ANGLE"
    return o


def box(name, x, y, z, m, bevel=.03):
    """Box from (min, max) pairs. Keep a bevel: a perfectly sharp edge catches no light and looks fake."""
    v = [(a, b, c) for a in x for b in y for c in z]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return mesh(name, v, f, m, bevel=bevel)


def rounded(profile, turns=3):
    """A lathe profile with its corners rounded off; the two ends stay where they are."""
    for _ in range(turns):
        cut = [tuple(k * i + (1 - k) * j for i, j in zip(a, b)) for a, b in zip(profile, profile[1:]) for k in (.75, .25)]
        profile = [profile[0], *cut, profile[-1]]
    return profile


def lathe(name, profile, m, at=(0, 0, 0), start_deg=0, end_deg=360, cut=None, segments=160):
    """Spin a profile [(radius, height), ...]. Stop short of 360 for a cut object; cut = material of the cut faces."""
    full = abs(end_deg - start_deg) >= 360
    a0, a1, n = math.radians(start_deg), math.radians(end_deg), len(profile)
    rings = segments if full else segments + 1
    v, f = [], []
    for i in range(rings):
        t = a0 + (a1 - a0) * i / segments
        v += [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), at[2] + h) for r, h in profile]
    for i in range(segments):
        j = (i + 1) % rings
        f += [(i * n + q, j * n + q, j * n + q + 1, i * n + q + 1) for q in range(n - 1)]
    if not full:
        f += [tuple(range(n)), tuple(range((rings - 1) * n + n - 1, (rings - 1) * n - 1, -1))]
    o = mesh(name, v, f, m, smooth=True)
    if not full:
        o.data.materials.append(cut or m)
        for p in o.data.polygons:
            if len(p.vertices) > 4 or (n <= 4 and p.index >= len(o.data.polygons) - 2):
                p.material_index, p.use_smooth = 1, False
    return o


def label(image, radius, z, height, width, at=(0, 0, 0), rough=.75):
    """Wrap a PNG around a cylinder, facing the camera. Match width:height to the PNG or the type will stretch."""
    m = mat("label", (1, 1, 1), rough)
    t = m.node_tree
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.abspath(str(image)))
    t.links.new(tex.outputs[0], _bsdf(m).inputs["Base Color"])
    seg, span, v, f = 48, width / radius, [], []
    for i in range(seg + 1):
        a = -math.pi / 2 - span / 2 + span * i / seg
        x, y = at[0] + radius * math.cos(a), at[1] + radius * math.sin(a)
        v += [(x, y, at[2] + z), (x, y, at[2] + z + height)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(seg)]
    me = bpy.data.meshes.new("label")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True
        for li, vi in zip(p.loop_indices, p.vertices):
            uv.data[li].uv = ((vi // 2) / seg, vi % 2)
    me.materials.append(m)
    o = bpy.data.objects.new("label", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def paper(image, w, h, at=(0, 0, 0), rot=0, bend=None, res=48, thick=.004, rough=.8, colour=(1, 1, 1), alpha=False):
    """A printed sheet lying flat (a page, ticket, note, receipt). image: PNG mapped across it, or None for blank.
    w, h: size in units (match the PNG's ratio). rot: turn about z in degrees. bend(u, v) -> lift in units,
    u and v from 0 to 1 across the sheet (a book page: lambda u, v: .3 * (1 - u) ** 2 for a rise into the gutter).
    alpha=True cuts the sheet to the PNG's transparent edge (a leaf, a torn note); use thick=0 with it.
    Lay it a hair above what it rests on (z + .002) so the two don't flicker."""
    m = mat("paper", colour, rough)
    if image:
        t = m.node_tree
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.abspath(str(image)))
        t.links.new(tex.outputs[0], _bsdf(m).inputs["Base Color"])
        if alpha:
            t.links.new(tex.outputs["Alpha"], _bsdf(m).inputs["Alpha"])
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    v, f = [], []
    for j in range(res + 1):
        for i in range(res + 1):
            u, vv = i / res, j / res
            x, y = (u - .5) * w, (vv - .5) * h
            v.append((at[0] + x * c - y * sn, at[1] + x * sn + y * c, at[2] + (bend(u, vv) if bend else 0)))
    for j in range(res):
        for i in range(res):
            k = j * (res + 1) + i
            f.append((k, k + 1, k + res + 2, k + res + 1))
    me = bpy.data.meshes.new("paper")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True
        for li, vi in zip(p.loop_indices, p.vertices):
            uv.data[li].uv = ((vi % (res + 1)) / res, (vi // (res + 1)) / res)
    me.materials.append(m)
    o = bpy.data.objects.new("paper", me)
    bpy.context.scene.collection.objects.link(o)
    if thick:
        sol = o.modifiers.new("thickness", "SOLIDIFY")
        sol.thickness, sol.offset = thick, -1
    return o


def area(at, rotation, size, watts, colour=(1, 1, 1), size_y=None):
    """Soft rectangular light, invisible to the camera. rotation in degrees; (0,0,0) points straight down."""
    d = bpy.data.lights.new("area", "AREA")
    d.energy, d.color, d.shape, d.size, d.size_y = watts, colour, "RECTANGLE", size, size_y or size
    o = bpy.data.objects.new("area", d)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, [math.radians(a) for a in rotation]
    o.visible_camera = False
    return o


def aim(at, to, size, watts, colour=(1, 1, 1)):
    """A lamp at one point that looks at another: no angles to work out."""
    e = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return area(at, [math.degrees(a) for a in e], size, watts, colour)


def window(x, y, bars_x=(), bars_y=(), sun=(-30, 21, 31), watts=27000, colour=(1, .84, .62), bar=.34, size=.9):
    """Low sun through a window onto z = 0 (a table top, or a wall seen with tilt=90). x, y: the (min, max) of the lit
    patch; bars_x, bars_y: where the bars' shadows fall (keep them off the words). A larger size blurs the edges. Pair it
    with ambient((.66, .78, 1), .8) so the shade stays open and cool. Turns a flat scene into a photograph of an evening."""
    k, iron = .29, mat("iron", (.05, .05, .05), .6)

    def shade(x0, x1, y0, y1):  # hangs between the sun and the wall, unseen by the camera
        px, py = [v + (sun[0] - v) * k for v in (x0, x1)], [v + (sun[1] - v) * k for v in (y0, y1)]
        box("shade", px, py, (sun[2] * k - .05, sun[2] * k + .05), iron, bevel=0).visible_camera = False
    for edge in ((-60, x[0], -60, 60), (x[1], 60, -60, 60), (*x, -60, y[0]), (*x, y[1], 60)):
        shade(*edge)
    for b in bars_x:
        shade(b - bar / 2, b + bar / 2, *y)
    for b in bars_y:
        shade(*x, b - bar / 2, b + bar / 2)
    return aim(sun, (0, 0, 0), size, watts, colour)


def ambient(colour=(.6, .65, .7), strength=.2):
    """Fill from everywhere. Keep it low: light needs a direction."""
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    if not w.node_tree:
        w.use_nodes = True
    n = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    n.inputs[0].default_value, n.inputs[1].default_value = (*colour, 1), strength


def camera(width=6, height=2, distance=15, tilt=0, shift_y=0, fstop=1.4, focus=None):
    """Eye-level camera; width = how many units the frame shows. shift_y > 0 moves objects DOWN the frame
    and keeps verticals straight (a view camera's rise). tilt in degrees looks down on the scene."""
    d = bpy.data.cameras.new("camera")
    o = bpy.data.objects.new("camera", d)
    s = bpy.context.scene
    s.collection.objects.link(o)
    s.camera = o
    t = math.radians(tilt)
    o.location = Vector((0, -distance * math.cos(t), height + distance * math.sin(t)))
    o.rotation_euler = (math.pi / 2 - t, 0, 0)
    d.sensor_fit, d.sensor_width, d.lens, d.shift_y = "HORIZONTAL", 36, 36 * distance / width, shift_y
    d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, focus or distance, fstop
    return o


def frame(width, height, unit, x, y, stand=2.4, distance=22, tilt=0, fstop=2, focus=None):
    """The camera for one format: the point (0, 0, 0), where objects stand, lands on pixel x, y, and one unit there is
    `unit` pixels. One call per format recomposes the same scene instead of cropping it. Returns spot(point), which
    gives the pixel [x, y] of any point in the scene, so live type can sit on a card, a sign or a page."""
    o, s = camera(width / unit, stand, distance, tilt, fstop=fstop, focus=focus), bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = width, height

    def spot(point):
        bpy.context.view_layer.update()
        p = world_to_camera_view(s, o, Vector(point))
        return [round(p.x * width, 1), round((1 - p.y) * height, 1)]
    now = spot((0, 0, 0))
    o.data.shift_x, o.data.shift_y = (now[0] - x) / width, (y - now[1]) / width
    return spot


def shoot(width, height, out, samples=160, look="AgX - Medium High Contrast", exposure=0, view="AgX"):
    """Render with Cycles, on the GPU when there is one. view="Standard" keeps printed graphics (a card, a sign)
    at their own colours; AgX greys and lifts them. Standard clips bright light, so lower the lamps or exposure."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    pref = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            pref.compute_device_type = kind
            pref.get_devices()
            gpus = [d for d in pref.devices if d.type == kind]
            if gpus:
                for d in pref.devices:
                    d.use = d.type == kind
                s.cycles.device = "GPU"
                break
        except Exception:
            continue
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transmission_bounces = samples, True, 14, 12
    s.cycles.transparent_max_bounces = 64  # five cut-out sheets on top of each other turn black at the usual 8
    s.view_settings.view_transform, s.view_settings.exposure = view, exposure
    s.view_settings.look = look if view == "AgX" else "None"
    s.render.resolution_x, s.render.resolution_y = width, height
    s.render.filepath = os.path.abspath(str(out))
    bpy.ops.render.render(write_still=True)
