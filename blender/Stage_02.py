"""Astronaut | 02 - suit and helmet review | Blender 5.3.
In a new Blender instance, open this file from Scripting and Run Script.
Or: blender --background --factory-startup --python-exit-code 1 --python Stage_02.py
Interactive runs create a separate scene without saving. Factory background runs
write a new, versioned file next to this script. No objects in existing work are edited.
"""

import math
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.cwd()
if "__file__" in globals() and (Path(__file__).parent / "References").is_dir():
    ROOT = Path(__file__).resolve().parent
if (
    not (ROOT / "References").is_dir()
    and bpy.context.space_data
    and bpy.context.space_data.type == "TEXT_EDITOR"
):
    ROOT = Path(bpy.path.abspath(bpy.context.space_data.text.filepath)).parent
VIEWS = ["Front", "Right", "Left", "Back"]


def source(view):
    return ROOT / "References" / ("Astronaut-" + view + ".png")


for view in VIEWS:
    if not source(view).is_file():
        raise FileNotFoundError(
            f"Keep the References folder beside Stage_02.py. Missing {source(view)}"
        )

# One Blender coordinate unit represents 1 mm. X is screen right in front view,
# the visor points toward -Y, and +Z points up. L and R name the wearer's limbs.
factory = bpy.app.background and "--factory-startup" in sys.argv and not bpy.data.filepath
old_scene = bpy.context.scene
scene = bpy.data.scenes.new("Astronaut | 02  Suit review")
bpy.context.window.scene = scene
if factory:
    bpy.data.scenes.remove(old_scene)
    for obj in list(bpy.data.objects):
        if not obj.users_scene:
            bpy.data.objects.remove(obj, do_unlink=True)
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Neutral studio")
scene.world.color = (0.13, 0.155, 0.19)
scene["Review"] = "Detail study. Separate overlapping masses. No unions, base or STL."
scene["Reference priority"] = "Front width and height, right profile depth. Boots leveled at Z=0."


def group(label):
    c = bpy.data.collections.new(label)
    scene.collection.children.link(c)
    return c


head = group("01   Helmet")
body = group("02   Suit and life support")
right = group("03   R   |   Forward fist")
left = group("04   L   |   Lower fist")
rear = group("05   R   |   Trailing leg")
lead = group("06   L   |   Leading leg")
refs = group("07   References   |   Axis views only")
refs.hide_render = True


def mat(label, rgb, metal=0.0, rough=0.58):
    m = bpy.data.materials.new(label)
    m.diffuse_color = (*rgb, 1)
    m.metallic = metal
    m.roughness = rough
    return m


ivory = mat("Chalk ceramic", (0.84, 0.785, 0.69))
canvas = mat("Pressure fabric", (0.54, 0.49, 0.43))
rubber = mat("Graphite seals", (0.084, 0.089, 0.097))
trim = mat("Gunmetal", (0.22, 0.225, 0.24), 0.35)
orange = mat("Rescue orange", (0.88, 0.164, 0.038))
glass = mat("Bronze visor", (0.42, 0.177, 0.041), 0.65, 0.18)
# Source pixel landmarks: horizontal center and crown / mean ground.
# Image empties are one-sided. Each appears only from its own axis with overlays on.
cal = {
    "Front": (500, 36, 1436, 0),
    "Right": (524, 37, 1409, -90),
    "Left": (500, 40, 1428, 90),
    "Back": (507, 34, 1434, 180),
}
for key in VIEWS:
    cx, top, ground, angle = cal[key]
    img = bpy.data.images.load(str(source(key)), check_existing=False)
    img.pack()
    ob = bpy.data.objects.new(
        key
        + "   |   "
        + {"Front": "1", "Back": "Ctrl 1", "Right": "Ctrl 3", "Left": "3"}[key]
        + "   numpad",
        None,
    )
    refs.objects.link(ob)
    ob.empty_display_type = "IMAGE"
    ob.data = img
    scale = 100 / (ground - top)
    ob.empty_display_size = max(img.size) * scale
    ob.empty_image_offset = (-cx / img.size[0], ground / img.size[1] - 1)
    ob.rotation_euler = (pi / 2, 0, radians(angle))
    ob.location = ob.rotation_euler.to_matrix() @ Vector((0, 0, -58))
    ob.empty_image_depth = "BACK"
    ob.empty_image_side = "FRONT"
    ob.show_empty_image_only_axis_aligned = True
    ob.show_empty_image_perspective = False
    ob.show_empty_image_orthographic = True
    ob.use_empty_image_alpha = True
    ob.color = (1, 1, 1, 0.52)
    ob.hide_select = True
    ob["Calibration (px)"] = [cx, top, ground]
    if factory:
        img.filepath = "//References/" + source(key).name


# Cross sections are in millimeters. Each form has a local pivot for pose edits.
def power(x, e):
    return math.copysign(abs(x) ** e, x)


def loft(c, name, m, origin, rows, rot=None, exp=1.0, sides=32, level=1):
    # (local height, x radius, y radius [, lateral shift, depth shift])
    verts = []
    faces = []
    for row in rows:
        z, rx, ry, *offset = row
        x, y = offset or (0, 0)
        for i in range(sides):
            a = i * 2 * pi / sides
            verts.append((x + rx * power(cos(a), exp), y + ry * power(sin(a), exp), z))
    for j in range(len(rows) - 1):
        for i in range(sides):
            a = j * sides + i
            b = j * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces += [tuple(reversed(range(sides))), tuple(range(len(verts) - sides, len(verts)))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    c.objects.link(ob)
    ob.location = origin
    if rot is not None:
        ob.rotation_euler = rot.to_euler()
    ob["Component"] = name
    mesh.materials.append(m)
    if level:
        sub = ob.modifiers.new("Soften primary form", "SUBSURF")
        sub.levels = sub.render_levels = level
    return ob


def tilt(x=0, y=0, z=0):
    return Euler(tuple(map(radians, (x, y, z)))).to_matrix()


def oval(c, name, m, pos, r, rot=None, e=1.0, v=1.0):
    rows = []
    for i in range(-9, 10):
        a = i * pi / 18
        w = max(0.005, power(cos(a), v))
        rows.append((r[2] * power(sin(a), v), r[0] * w, r[1] * w))
    return loft(c, name, m, pos, rows, rot, e, 40, 0)


def slab(c, name, m, pos, r, rot=None, e=0.45, b=0.24):
    x, y, h = r
    return loft(
        c,
        name,
        m,
        pos,
        [
            (z * h, x * k, y * k)
            for z, k in [
                (-1, 0.78),
                (-1, 0.92),
                (-1 + b * 0.33, 0.99),
                (-1 + b, 1),
                (1 - b, 1),
                (1 - b * 0.33, 0.99),
                (1, 0.92),
                (1, 0.78),
            ]
        ],
        rot,
        e,
    )


def link(c, name, m, a, b, sections, e=0.95):
    d = Vector(b) - Vector(a)
    axis = d.normalized()
    u = Vector((0, 1, 0)).cross(axis)
    if u.length < 0.32:
        u = Vector((1, 0, 0)).cross(axis)
    u.normalize()
    rot = Matrix((u, axis.cross(u), axis)).transposed()
    return loft(c, name, m, a, [(t * d.length, x, y) for t, x, y in sections], rot, e)


def cuff(c, name, m, a, b, r, h):
    slab(
        c,
        name,
        m,
        a,
        (r, r, h),
        (Vector(b) - Vector(a)).to_track_quat("Z", "Y").to_matrix(),
        0.97,
        0.35,
    )


# Reconstruct the approved blockout before attaching the detail layers.
oval(head, "Pressure helmet", ivory, (-0.15, -5.5, 90.05), (8.48, 9.65, 9.95), None, 0.98, 0.97)
loft(
    head,
    "Visor surround",
    rubber,
    (0, -10.28, 89.0),
    [
        (-2.2, 6.72, 6.53),
        (0.3, 7.56, 7.36),
        (1.45, 7.59, 7.48),
        (2.05, 7.41, 7.24),
        (2.5, 7.03, 6.93),
        (2.75, 6.21, 6.12),
        (2.78, 4.0, 4.0),
    ],
    tilt(94),
    0.92,
    48,
)
loft(
    head,
    "Visor volume",
    glass,
    (0, -10.28, 89.0),
    [
        (1.78, 6.89, 6.76),
        (2.53, 6.85, 6.68),
        (3.6, 6.54, 6.28),
        (4.98, 5.36, 5.27),
        (5.89, 3.62, 3.55),
        (6.27, 1.91, 1.82),
        (6.39, 0.52, 0.5),
    ],
    tilt(94),
    0.94,
    48,
)
for sign, side in [(-1, "R"), (1, "L")]:
    slab(
        head,
        side + "  Helmet hinge",
        trim,
        (sign * 8.16, -5.7, 90.2),
        (2.8, 2.8, 0.72),
        tilt(0, 90),
        1,
        0.48,
    )
slab(head, "Neck opening", rubber, (0, -4.82, 81.9), (9.42, 9.3, 2.62), tilt(18), 0.99)
slab(head, "Collar volume", ivory, (0, -4.87, 81.2), (9.97, 9.7, 1.02), tilt(18), 0.97, 0.5)

# Torso leans gently toward the lead step.
loft(
    body,
    "Flexible waist",
    rubber,
    (0, 0, 56),
    [
        (-4, 8.4, 6.5, 0, -0.7),
        (-2, 9.2, 7.3, 0, -1),
        (2, 9.55, 7.35, 0, -1.65),
        (8, 10.6, 8.2, 0, -2.6),
        (12, 10, 7.8, 0, -2.9),
    ],
    exp=0.79,
)
loft(
    body,
    "Chest shell",
    ivory,
    (0, 0, 72),
    [
        (-10, 6.2, 6.5, 0, -4.2),
        (-9.5, 8.1, 7.7, 0, -4.05),
        (-7, 11.5, 9.3, 0, -3.75),
        (-3, 13.1, 10.12, 0, -3.5),
        (2.5, 13.35, 9.72, 0, -3.52),
        (6, 12.85, 8.95, 0, -3.5),
        (8.3, 10.85, 7.95, 0, -3.52),
        (9.1, 7.85, 6.95, 0, -3.7),
    ],
    exp=0.73,
)
slab(body, "Chest unit mass", ivory, (0.45, -13.55, 70.45), (4.43, 1.38, 2.85), tilt(3), 0.4, 0.36)
slab(
    body, "Life support volume", ivory, (0, 9.65, 76.15), (14.18, 5.43, 13.05), tilt(5), 0.43, 0.24
)
slab(body, "Waist belt", trim, (-0.3, -1.38, 54.85), (11.52, 8.46, 1.95), tilt(6, 2), 0.8, 0.3)
loft(
    body,
    "Pelvis and seat",
    canvas,
    (-0.25, -0.65, 49.5),
    [
        (-6.8, 4.3, 4.55),
        (-5.82, 8, 6.5),
        (-3.2, 11.4, 7.68),
        (1, 12.68, 8.67),
        (4.1, 11.35, 8.1),
        (6.1, 9.66, 7.52),
    ],
    tilt(5),
    0.85,
)

# Arms are independent so elbow positions and hand scale can be reviewed.
for c, s, shoulder, elbow, wrist, fist in [
    (
        right,
        "R",
        (-14.35, 0.35, 75.1),
        (-22.55, -1.58, 63.48),
        (-20.6, -13.68, 60.78),
        (-16.96, -19.25, 59.08),
    ),
    (
        left,
        "L",
        (14.3, 1.55, 74.55),
        (20.62, 10.36, 60.85),
        (24.08, 15.53, 51.19),
        (23.46, 17.75, 45.95),
    ),
]:
    link(
        c,
        s + "  Upper arm",
        rubber,
        shoulder,
        elbow,
        [
            (-0.24, 3, 3),
            (-0.11, 5.3, 5.44),
            (0.2, 5.96, 5.85),
            (0.68, 5.08, 5.35),
            (0.89, 4.87, 4.88),
            (1.1, 4.33, 4.32),
            (1.2, 2.5, 2.6),
        ],
    )
    length = 0.42 if s == "R" else 0.61
    link(
        c,
        s + "  Shoulder guard",
        orange,
        shoulder,
        elbow,
        [
            (-0.35, 1.65, 1.65),
            (-0.29, 4.26, 4.2),
            (-0.13, 5.88, 5.76),
            (0.06, 6.22, 6.05),
            (length - 0.09, 5.91, 5.87),
            (length, 5.74, 5.67),
            (length + 0.02, 5.32, 5.21),
        ],
        0.86,
    )
    oval(c, s + "  Elbow", rubber, elbow, (4.63, 4.62, 4.68))
    link(
        c,
        s + "  Gauntlet",
        ivory,
        elbow,
        wrist,
        [
            (0.06, 4.04, 4.03),
            (0.14, 4.8, 4.85),
            (0.39, 4.78, 4.81),
            (0.86, 3.74, 3.81),
            (0.93, 3.61, 3.66),
            (0.97, 3.12, 3.1),
        ],
        0.81,
    )
    cuff(c, s + "  Wrist joint", trim, wrist, fist, 3.92, 1.34)
    link(
        c,
        s + "  Closed glove",
        rubber,
        wrist,
        fist,
        [
            (0.04, 2.82, 2.77),
            (0.25, 3.21, 3.17),
            (0.65, 3.9, 3.63),
            (1.24, 3.77, 3.59),
            (1.53, 3.11, 3.04),
            (1.59, 2, 2),
        ],
        0.69,
    )
    thumb = Vector(fist) + Vector((2.56, -0.62, 1.24) if s == "R" else (-2.62, -1.4, 0.35))
    oval(c, s + "  Thumb mass", rubber, thumb, (1.62, 2.17, 2.32), tilt(22, 0, 0), 0.76, 0.85)

# Feet share a flat ground plane. Knee directions follow the front and right photos.
for c, s, hip, knee, ankle, yaw in [
    (rear, "R", (-7.1, 1.55, 49.36), (-16.4, 11.65, 29.33), (-21.65, 24.41, 8.42), -11),
    (lead, "L", (7.3, -3.14, 49.55), (12.28, -17.47, 35.28), (16.27, -16.43, 8.48), 11),
]:
    link(
        c,
        s + "  Thigh",
        canvas,
        hip,
        knee,
        [
            (-0.26, 3.7, 4.2),
            (-0.18, 6.74, 7.01),
            (0.05, 8.32, 8.14),
            (0.4, 8.15, 8.04),
            (0.68, 6.92, 7.12),
            (0.74, 7.14, 7.04),
            (0.82, 6.36, 6.3),
            (0.94, 4.75, 4.8),
        ],
        0.91,
    )
    oval(c, s + "  Knee seal", rubber, knee, (5.95, 6.51, 6.64))
    offset = (-1.10, -5.58, -2.05) if s == "R" else (1.04, -5.06, -0.66)
    oval(
        c,
        s + "  Knee shield",
        orange,
        Vector(knee) + Vector(offset),
        (4.62, 2.74, 5.61),
        tilt(30 if s == "R" else 6, -13 if s == "R" else 8, yaw),
        0.65,
        0.69,
    )
    link(
        c,
        s + "  Calf",
        canvas,
        knee,
        ankle,
        [
            (0.11, 4.91, 4.93),
            (0.26, 6.3, 6.18),
            (0.39, 6.44, 6.15),
            (0.69, 4.9, 5.24),
            (0.9, 4.18, 4.71),
            (1.08, 4.14, 4.21),
        ],
    )
    a = Vector(knee).lerp(Vector(ankle), 0.23)
    b = Vector(knee).lerp(Vector(ankle), 0.88)
    off = Vector(
        (0.62 if s == "L" else -0.52, -4.7 if s == "R" else -5.1, -3 if s == "R" else -0.16)
    )
    link(
        c,
        s + "  Shin plate",
        ivory,
        a + off,
        b + off,
        [
            (-0.03, 2.82, 1.45),
            (0.05, 4.25, 2.36),
            (0.17, 4.52, 2.58),
            (0.64, 3.66, 2.14),
            (0.95, 3.02, 1.78),
            (1, 2.91, 1.47),
        ],
        0.61,
    )
    x, y, _ = ankle
    slab(c, s + "  Ankle seal", rubber, ankle, (4.46, 4.93, 2.32), tilt(0, 0, yaw), 0.84)
    loft(
        c,
        s + "  Boot",
        (ivory),
        (x, y, 0),
        [
            (1.12, 5.37, 9.16, 0, -3.15),
            (2.65, 5.46, 9.26, 0, -3.15),
            (4.46, 5.16, 8.89, 0, -3.13),
            (5.12, 4.96, 8.06, 0, -2.62),
            (6.16, 4.72, 5.84, 0, -0.94),
            (8.32, 4.56, 5.15, 0, -0.03),
            (9.37, 4.32, 4.52, 0, 0),
        ],
        tilt(0, 0, yaw),
        0.61,
    )
    loft(
        c,
        s + "  Sole",
        rubber,
        (x, y, 0),
        [
            (0, 5.12, 9.12, 0, -3.09),
            (0, 5.49, 9.49, 0, -3.09),
            (0.37, 5.56, 9.61, 0, -3.09),
            (1.76, 5.56, 9.61, 0, -3.09),
            (2.15, 5.37, 9.35, 0, -3.09),
        ],
        tilt(0, 0, yaw),
        0.52,
    )


# Stage 2. All fittings remain independent closed forms under their host meshes.
# Dimensions, relief and recess depths are in mm. Material color is a review aid.
from mathutils.bvhtree import BVHTree

bpy.context.view_layer.update()
base = {ob["Component"]: ob for ob in scene.objects if ob.type == "MESH"}
original = {o: o.matrix_world.copy() for o in base.values()}
deps = bpy.context.evaluated_depsgraph_get()
trees = {}
for n, o in base.items():
    ev = o.evaluated_get(deps)
    trees[o] = BVHTree.FromPolygons(
        [v.co.copy() for v in ev.data.vertices], [p.vertices[:] for p in ev.data.polygons]
    )
carbon = mat("Deep recess", (0.028, 0.035, 0.047))
web = mat("Harness webbing", (0.137, 0.141, 0.145))
steel = mat("Brushed titanium", (0.41, 0.42, 0.435), 0.48, 0.36)
bone = mat("Ceramic edge", (0.647, 0.603, 0.54))
cyan = mat("Cool status lamps", (0.06, 0.71, 0.94), 0.12, 0.24)
rust = mat("Anodized edge", (0.53, 0.074, 0.01))
I = Matrix.Identity(3)


def host(s, part):
    return base[s + "  " + part]


def attach(p, o):
    o.parent = p
    return o


def part(p, n, m, xyz, r, rot=I, e=0.35, b=0.36):
    return attach(p, slab(p.users_collection[0], n, m, xyz, r, rot, e, b))


def disk(p, n, m, xyz, rad, thick, rot=I):
    return part(p, n, m, xyz, (rad, rad, thick / 2), rot, 0.999, 0.46)


def raised(p, n, m, vs, fs, bev):
    me = bpy.data.meshes.new(n)
    # Keep the pivot close to this particular fitting.
    pivot = sum(vs, Vector()) / len(vs)
    me.from_pydata([v - pivot for v in vs], [], fs)
    me.update()
    ob = bpy.data.objects.new(n, me)
    p.users_collection[0].objects.link(ob)
    me.materials.append(m)
    ob.location = pivot
    for poly in me.polygons:
        poly.use_smooth = True
    if bev:
        mod = ob.modifiers.new("Edge roll", "BEVEL")
        mod.width = bev
        mod.segments = 3
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.54
        mod.harden_normals = True
        mod.use_clamp_overlap = True
        wt = ob.modifiers.new("Face shading", "WEIGHTED_NORMAL")
        wt.keep_sharp = True
    return attach(p, ob)


# A cut-corner plate sampled on the evaluated parent. Local front is -Y.
# Relief is measured from the actual curved suit surface, including at the edges.
misses = []


def patch(
    p,
    n,
    m,
    x,
    z,
    w,
    h,
    depth=0.62,
    bottom=-0.52,
    cut=0.32,
    turn=I,
    skew=0,
    taper=0,
    bev=0.115,
    steps=6,
):
    tree = trees[p]
    axis = turn @ Vector((0, 1, 0))
    rows = max(3, round(steps * h / max(w, 2)))
    rows = min(rows, 15)
    cut = min(cut, w * 0.28, h * 0.28)
    zs = sorted(
        set(
            [-h * 0.5, h * 0.5]
            + [-h * 0.5 + cut + (h - 2 * cut) * j / rows for j in range(rows + 1)]
        )
    )
    nx = steps + 1
    uv = []
    for t in zs:
        a = t / h
        radius = (w * 0.5) * (1 + a * taper) - max(0, abs(t) - h * 0.5 + cut)
        for i in range(nx):
            q = turn @ Vector((x + skew * a + radius * (2 * i / steps - 1), -65, z + t))
            hit = tree.ray_cast(q, axis)[0]
            uv.append(hit)
    if None in uv:
        misses.append((n, uv.count(None), len(uv)))
        # For edges just past a silhouette, extrapolate the nearest sampled depth.
        if all(q is None for q in uv):
            raise ValueError(n)
        for k, q in enumerate(uv):
            if q is not None:
                continue
            t = zs[k // nx]
            a = t / h
            radius = (w * 0.5) * (1 + a * taper) - max(0, abs(t) - h * 0.5 + cut)
            u = turn @ Vector((x + skew * a + radius * (2 * (k % nx) / steps - 1), 0, z + t))
            nearest = min(
                (v for v in uv if v is not None), key=lambda v: (v - u).cross(axis).length
            )
            uv[k] = u + axis * nearest.dot(axis)
    vs = [q - axis * d for d in (depth, bottom) for q in uv]
    fs = []
    N = len(uv)
    for j in range(len(zs) - 1):
        for i in range(steps):
            k = j * nx + i
            f = (k, k + 1, k + nx + 1, k + nx)
            fs.extend([f, tuple(N + a for a in reversed(f))])
    outline = (
        list(range(nx))
        + list(range(2 * nx - 1, N, nx))
        + list(range(N - 2, N - nx - 1, -1))
        + list(range(N - 2 * nx, 0, -nx))
    )
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        fs.append((b, a, a + N, b + N))
    return raised(p, n, m, vs, fs, bev)


# Wrap a band around a tapered shaft, using that shaft's local axis.
def band(p, n, m, z, h, relief=0.4, turn=I):
    tree = trees[p]
    count = 64
    vs = []
    fs = []
    for dz, d in [
        (-h / 2, -0.55),
        (-h / 2, relief * 0.65),
        (-h * 0.32, relief),
        (h * 0.32, relief),
        (h / 2, relief * 0.65),
        (h / 2, -0.55),
    ]:
        for i in range(count):
            a = 2 * pi * i / count
            r = Vector((cos(a), sin(a), 0))
            r = turn @ r
            point = tree.ray_cast(turn @ Vector((0, 0, z + dz)) + r * 35, -r)[0]
            if point is None:
                raise ValueError((n, z + dz))
            vs.append(point + r * d)
    for j in range(6):
        for i in range(count):
            k = j * count + i
            l = j * count + (i + 1) % count
            fs.append((k, l, (l + count) % len(vs), (k + count) % len(vs)))
    return raised(p, n, m, vs, fs, 0)


# Helmet. Keep the original crown, center, visor and collar locations.
shell = base["Pressure helmet"]
rim = base["Visor surround"]
visor = base["Visor volume"]
# Extend the upper lip past the curved crown without translating the helmet.
for o in (rim, visor):
    for v in o.data.vertices:
        v.co.z += 0.58 + 0.105 * v.co.y
    o.data.update()
port = attach(
    rim,
    loft(
        head,
        "Ceramic face port",
        ivory,
        (0, 0, 0),
        [
            (-1.8, 7.26, 7.28),
            (0.35, 7.88, 7.75),
            (1.25, 7.94, 7.82),
            (2.08, 7.91, 7.78),
            (2.45, 7.62, 7.51),
            (2.57, 7.48, 7.29),
            (2.58, 7.12, 7.0),
        ],
        None,
        0.93,
        64,
        1,
    ),
)
for v in port.data.vertices:
    v.co.z += v.co.y * 0.107
ret = attach(
    rim,
    loft(
        head,
        "Visor seal",
        carbon,
        (0, 0, 0),
        [
            (1.5, 7.18, 7.14),
            (2.32, 7.55, 7.39),
            (2.8, 7.47, 7.28),
            (3.12, 7.12, 6.95),
            (3.18, 6.67, 6.55),
            (3.12, 6.23, 6.11),
        ],
        None,
        0.93,
        64,
        1,
    ),
)
for v in ret.data.vertices:
    v.co.z += v.co.y * 0.107
for s, k in [("R", -1), ("L", 1)]:
    hinge = host(s, "Helmet hinge")
    disk(hinge, s + "  Hinge gasket", carbon, (0, 0, k * 0.61), 2.57, 0.68)
    disk(hinge, s + "  Locking disc", bone, (0, 0, k * 0.93), 2.22, 0.68)
    disk(hinge, s + "  Hinge inset", trim, (0, 0, k * 1.28), 1.69, 0.52)
    disk(hinge, s + "  Hinge hub", steel, (0, 0, k * 1.58), 0.77, 0.35)
    patch(
        shell,
        s + "  Temple panel",
        bone,
        k * 0.8,
        0.95,
        5.25,
        5.3,
        0.36,
        -0.55,
        0.83,
        tilt(0, 0, k * 52),
        skew=k * 1.28,
    )
    patch(
        shell,
        s + "  Temple port",
        carbon,
        k * 1.2,
        1.02,
        0.85,
        2.36,
        0.62,
        0.12,
        0.21,
        tilt(0, 0, k * 52),
        skew=k * 0.4,
        bev=0.07,
        steps=3,
    )
    patch(
        shell,
        s + "  Crown rail",
        bone,
        k * 4.17,
        2.05,
        0.59,
        5.5,
        0.36,
        -0.44,
        0.18,
        tilt(-39),
        skew=-k * 0.72,
        steps=3,
        bev=0.08,
    )
    disk(rim, s + "  Brow catch", trim, (k * 5.2, 5.47, 2.68), 0.46, 1.07)
patch(
    shell, "Occipital panel", bone, 0, 2.2, 8.4, 5.35, 0.39, -0.58, 0.97, tilt(0, 0, 180), taper=0.2
)
patch(shell, "Rear helmet lock", trim, 0, 0.4, 3.5, 0.85, 0.72, 0.14, 0.2, tilt(0, 0, 180))
neck = base["Neck opening"]
band(neck, "Upper pressure seal", steel, 1.77, 0.86, 0.35)
band(neck, "Collar inset", trim, 0.41, 0.6, 0.32)
collar = base["Collar volume"]
part(collar, "Collar clasp", trim, (0, -9.34, 0.8), (1.79, 1.12, 1.8))
part(collar, "Locking tab", ivory, (0, -10.34, 1.03), (1.14, 0.5, 1.21))
part(collar, "Clasp grip", web, (0, -10.74, 1.25), (0.77, 0.29, 0.34))
# Breastplate and tapered harness.
ch = base["Chest shell"]
patch(ch, "Sternum plate", bone, 0, -0.8, 14.95, 13.64, 0.39, -0.5, 2.42, taper=0.33)
patch(ch, "Central ceramic panel", ivory, 0, -0.77, 13.7, 12.66, 0.72, 0.15, 2.32, taper=0.32)
patch(ch, "Chest bridge", bone, 0, 3.82, 7.84, 1.31, 0.99, 0.43, 0.5, taper=0.27)
patch(ch, "Lower chest lock", trim, 0, -6.42, 4.38, 0.79, 0.99, 0.41, 0.21)
for s, k in [("R", -1), ("L", 1)]:
    patch(ch, s + "  Harness", web, k * 8.65, 0.59, 2.84, 14.08, 0.78, -0.67, 0.49, skew=k * 2)
    patch(
        ch,
        s + "  Shoulder fitting",
        ivory,
        k * 9.22,
        5.86,
        3.45,
        3.42,
        1.1,
        0.07,
        0.47,
        skew=k * 0.8,
    )
    for i, (z, w) in enumerate([(2.53, 3.22), (-1.91, 3.04)]):
        x = k * (8.65 + (z - 0.59) * 0.142)
        patch(ch, s + "  Strap slide", steel, x, z, w, 2.15, 1.29, 0.42, 0.4, skew=k * 0.31)
        patch(
            ch,
            s + "  Strap center",
            rubber,
            x,
            z,
            w - 1.09,
            1.01,
            1.49,
            0.89,
            0.17,
            skew=k * 0.14,
            bev=0.08,
        )
    patch(
        ch, s + "  Side return", web, k * 9.22, -3.72, 2.24, 3.08, 0.74, -0.57, 0.26, skew=-k * 2.87
    )
    patch(
        ch,
        s + "  Side rib",
        bone,
        0,
        0.08,
        6.6,
        9.73,
        0.46,
        -0.58,
        0.83,
        tilt(0, 0, k * 78),
        skew=k * 1.1,
    )
console = base["Chest unit mass"]
part(console, "Display bezel", trim, (0, -1.34, 0), (3.75, 0.6, 2.14), I, 0.37)
part(console, "Display glass", carbon, (0, -1.92, 0), (3.24, 0.38, 1.55))
for i in range(4):
    part(console, "Oxygen readout", cyan, (-2.19 + i * 0.96, -2.32, 0), (0.27, 0.23, 0.84), I, 0.29)
disk(console, "Regulator knob", steel, (2.04, -2.31, 0), 0.78, 0.55, tilt(90))
disk(console, "Regulator lamp", cyan, (2.04, -2.59, 0), 0.4, 0.26, tilt(90))
flex = base["Flexible waist"]
for z in (1.99, 3.63, 5.29, 6.95):
    band(flex, "Torso bellows", rubber, z, 0.97, 0.48)
patch(flex, "Abdominal bib", canvas, 0, 4.03, 7.58, 8.4, 0.87, -0.44, 0.84, taper=0.3)
for k in [-1, 1]:
    patch(
        flex,
        "Bib seam",
        bone,
        k * 3.08,
        3.71,
        0.53,
        6.05,
        1.15,
        0.48,
        0.13,
        skew=k * 0.79,
        steps=3,
        bev=0.06,
    )

# Field belt, side pouches and buckle.
belt = base["Waist belt"]
for k in (-1, 1):
    for a in [32, 142]:
        side = tilt(0, 0, k * a)
        patch(belt, "Webbing loop", bone, 0, 0, 1.43, 3.86, 0.64, -0.53, 0.22, side)
    for a in [61, 112]:
        side = tilt(0, 0, k * a)
        # Pouches span the height of the belt and overhang its lower edge.
        case = part(
            belt,
            "Utility pouch",
            bone,
            side @ Vector((0, -11.0, -0.26)),
            (2.26, 1.74, 2.94),
            side,
            0.41,
        )
        part(case, "Pouch flap", ivory, (0, -1.58, 0.89), (2.14, 0.55, 1.26), I, 0.43)
        part(case, "Pouch snap", trim, (0, -2.06, 0.35), (0.51, 0.24, 0.42))
for a in (0, 180):
    swivel = tilt(0, 0, a)
    buckle = part(
        belt, "Buckle housing", steel, swivel @ Vector((0, -8.42, 0)), (3.72, 0.94, 2.02), swivel
    )
    part(buckle, "Buckle tongue", web, (0, -0.89, 0), (2.08, 0.44, 1.69))
    for k in [-1, 1]:
        part(buckle, "Buckle hook", ivory, (k * 2.46, -0.99, 0), (0.56, 0.45, 1.98))
# Life support pack. Back, side and upper vents share the same recessed grille language.
pack = base["Life support volume"]
back = tilt(0, 0, 180)


def grille(p, label, x, z, w, h, turn, count, depth=0.82):
    patch(p, label + " frame", bone, x, z, w, h, depth, -0.6, min(w, h) * 0.16, turn)
    patch(
        p, label + " well", carbon, x, z, w - 1.03, h - 1.09, depth + 0.22, depth - 0.27, 0.39, turn
    )
    spacing = (h - 1.64) / count
    for j in range(count):
        patch(
            p,
            label + " vane",
            trim,
            x,
            z + spacing * (j - (count - 1) / 2),
            w - 1.62,
            spacing * 0.54,
            depth + 0.58,
            depth - 0.04,
            0.11,
            turn,
            bev=0.079,
            steps=5,
        )


patch(pack, "Life support spine", bone, 0, -1, 14, 20.5, 0.46, -0.66, 2.28, back, taper=0.15)
patch(pack, "Tank cover", ivory, 0, -1.03, 12.94, 19.53, 0.84, 0.16, 2.1, back, taper=0.15)
grille(pack, "Exchanger", 0, 2.57, 11.7, 6.65, back, 3, 1.47)
patch(pack, "Service lid", bone, 0, -2.71, 7.22, 3.38, 1.25, 0.49, 0.86, back, taper=0.28)
patch(pack, "Pack meter", trim, 0, -7.19, 8.76, 4.03, 1.42, 0.58, 0.76, back)
patch(pack, "Pack meter glass", carbon, 0, -7.19, 7.3, 2.96, 1.69, 1.17, 0.46, back)
for i in range(-2, 3):
    patch(
        pack,
        "Pack light",
        cyan,
        i * 1.16,
        -7.21,
        0.56,
        1.56,
        1.98,
        1.24,
        0.09,
        back,
        steps=3,
        bev=0.065,
    )
for k in (-1, 1):
    side = tilt(0, 0, k * 90)
    grille(pack, "Intake", k * 9.79, 6.69, 5.56, 8.36, back, 5)
    grille(pack, "Side duct", 0, 5.94, 5.54, 8.14, side, 5)
    grille(pack, "Forward duct", k * 10.95, 8.36, 4.23, 6.28, I, 4, 0.48)
    grille(pack, "Upper duct", k * 10.25, 0, 4.12, 4.55, tilt(-90), 3, 0.45)
    for face, x in [(back, k * 9.51), (side, 0)]:
        patch(pack, "Access latch frame", bone, x, -4.02, 3.57, 6.89, 0.64, -0.45, 0.71, face)
        patch(pack, "Access latch", carbon, x, -4.02, 2.68, 5.72, 0.91, 0.31, 0.49, face)
        patch(pack, "Latch grip", steel, x, -3.7, 1.41, 3.67, 1.31, 0.61, 0.32, face)
        patch(pack, "Pack indicator", cyan, x, 1.03, 2.42, 0.74, 0.65, -0.51, 0.12, face)
    patch(pack, "Lower bumper", bone, k * 9.5, -9.85, 5.62, 3.78, 0.74, -0.65, 0.79, back)
    patch(pack, "Lower bumper inset", web, k * 9.5, -9.85, 3.18, 1.15, 1.05, 0.34, 0.24, back)

# Local coordinates on limbs run from shoulder to hand or hip to ankle.
for s, k in [("R", -1), ("L", 1)]:
    sh = host(s, "Shoulder guard")
    arm = host(s, "Upper arm")

    # Direction outward in the limb coordinate frame.
    def side_at(o, normal):
        v = original[o].to_3x3().transposed() @ Vector(normal)
        return tilt(0, 0, math.degrees(math.atan2(v.x, -v.y)))

    external = side_at(sh, (k, -0.21, 0.1))
    if s == "L":
        for z in [4.58, 7.41]:
            band(sh, "L  Twin white bands", ivory, z, 1.45, 0.38)
    patch(
        sh,
        s + "  Deltoid cap",
        orange,
        0,
        0.09,
        7.27,
        5.76,
        0.49,
        -0.65,
        1.04,
        external,
        taper=0.27,
    )
    for x in [-2.51, 2.51]:
        patch(
            sh,
            s + "  Shoulder rivet",
            steel,
            x,
            1.95,
            0.72,
            0.72,
            0.7,
            0.17,
            0.21,
            external,
            steps=3,
            bev=0.072,
        )
    stop = 5.85 if s == "R" else 10.14
    band(sh, s + "  Shoulder lip", rust, stop - 0.22, 0.68, 0.28)
    band(arm, s + "  Pressure sleeve", canvas, stop + 2.33, 3.79, 0.39)
    band(arm, s + "  Sleeve seam", bone, stop + 3.83, 0.71, 0.51)
    for z in [stop + 4.9, stop + 6.26]:
        band(arm, s + "  Arm bellows", rubber, z, 0.78, 0.36)
    gaunt = host(s, "Gauntlet")
    outside = side_at(gaunt, (k, -0.25, 0.16))
    glen = 12.51 if s == "R" else 11.56
    band(gaunt, s + "  Gauntlet rim", bone, 2.13, 1.02, 0.36)
    patch(
        gaunt,
        s + "  Cuff plate",
        bone,
        0,
        glen * 0.51,
        5.4,
        6.47,
        0.52,
        -0.65,
        0.95,
        outside,
        taper=-0.21,
    )
    patch(
        gaunt,
        s + "  Cuff armor",
        ivory,
        0,
        glen * 0.51,
        4.76,
        5.71,
        0.85,
        0.12,
        0.74,
        outside,
        taper=-0.21,
    )
    patch(gaunt, s + "  Cuff slot", web, 0, glen * 0.53, 0.85, 3.35, 1.07, 0.53, 0.22, outside)
    wrist = host(s, "Wrist joint")
    for z in [-0.53, 0.83]:
        band(wrist, s + "  Wrist flange", steel, z, 0.66, 0.56)
    glove = host(s, "Closed glove")
    # Four closed fingers nest into the mitten, with no free tips.
    clenched = side_at(glove, (-0.12, -1, 0.22) if s == "R" else (-0.55, -1, 0))
    outer = side_at(glove, (k, -0.15, 0.15))
    tip = 6.8 if s == "R" else 5.64

    # The raised fist turns its knuckles toward the front camera. The other hand
    # drops naturally beside the hip. Leave the approved wrist/fist pivots intact.
    if s == "R":
        local = original[glove].inverted()
        # Let the finger pads define the forward contour of the approved fist.
        for v in glove.data.vertices:
            if v.co.z > 4.5:
                v.co.z = 4.5 + 0.56 * (v.co.z - 4.5)
        glove.data.update()
        for i in range(4):
            f = Vector(
                (-16.22 - 0.28 * abs(i - 1.9), -22.19 + 0.28 * abs(i - 1.68), 56.17 + 1.73 * i)
            )
            for label, color, shift, dim in [
                ("Curled finger", rubber, (0, 0, 0), (3.22, 1.66, 1.075)),
                ("Knuckle pad", ivory, (-0.85, -1.48, 0.05), (1.45, 0.63, 0.716)),
            ]:
                ob = oval(
                    right,
                    "R  " + label,
                    color,
                    local @ (f + Vector(shift)),
                    dim,
                    local.to_3x3() @ tilt(-6, 9, -6),
                    0.59,
                    0.63,
                )
                attach(glove, ob)
        attach(
            glove,
            oval(
                right,
                "R  Thumb curl",
                rubber,
                local @ Vector((-14.48, -21.2, 61.25)),
                (1.93, 1.84, 1.51),
                local.to_3x3() @ tilt(0, 17, 0),
                0.77,
                0.85,
            ),
        )
    else:
        for i in range(4):
            x = (i - 1.5) * 1.53
            patch(
                glove,
                s + "  Finger",
                web,
                x,
                tip + 0.14,
                1.48,
                tip * 0.86,
                0.55,
                -0.49,
                0.34,
                clenched,
                bev=0.19,
                steps=4,
            )
            patch(
                glove,
                s + "  Finger guard",
                bone,
                x,
                tip + 0.51,
                1.19,
                2.53,
                0.89,
                0.21,
                0.24,
                clenched,
                bev=0.12,
                steps=4,
            )
    patch(glove, s + "  Hand armor", ivory, 0, tip * 0.62, 4.68, 4.08, 0.56, -0.5, 0.72, outer)
    patch(glove, s + "  Palm ridge", bone, 0, tip * 0.63, 3.06, 2.52, 0.82, 0.24, 0.5, outer)
    thumb = host(s, "Thumb mass")
    patch(thumb, s + "  Thumb tip", bone, 0, 0, 2.26, 2.96, 0.61, -0.43, 0.42, tilt(0, 0, -k * 33))

    # Canvas cargo pockets, pressurized knee joints, raised shin armor.
    thigh = host(s, "Thigh")
    out = side_at(thigh, (k, -0.14, 0.1))
    front = side_at(thigh, (k * 0.26, -1, 0.3))
    patch(
        thigh,
        s + "  Cargo pouch",
        canvas,
        0,
        9.38,
        9.53,
        12.48,
        1.22,
        -0.58,
        0.85,
        out,
        taper=-0.08,
        bev=0.25,
    )
    patch(thigh, s + "  Pocket welt", bone, 0, 10.94, 8.58, 8.13, 1.57, 0.62, 0.61, out, bev=0.17)
    patch(thigh, s + "  Pocket fabric", canvas, 0, 10.84, 7.72, 7.13, 1.79, 1.36, 0.48, out)
    patch(thigh, s + "  Pocket flap", canvas, 0, 5.43, 9.88, 3.57, 2.08, 0.76, 0.63, out, bev=0.21)
    for x in [-3.41, 3.41]:
        patch(
            thigh, s + "  Pocket snap", steel, x, 5.85, 0.87, 0.87, 2.36, 1.72, 0.24, out, steps=3
        )
    patch(
        thigh,
        s + "  Leg seam",
        bone,
        0,
        10.81,
        0.57,
        11.98,
        0.27,
        -0.44,
        0.2,
        front,
        skew=-k * 1.67,
        steps=3,
        bev=0.075,
    )

    knee = host(s, "Knee shield")
    patch(knee, s + "  Knee rim", rust, 0, -0.18, 7.35, 8.38, 0.48, -0.42, 1.15, I, taper=0.1)
    patch(knee, s + "  Knee armor", orange, 0, -0.18, 6.68, 7.67, 0.89, 0.18, 1.08, I, taper=0.1)
    patch(knee, s + "  Knee lip", rust, 0, -2.95, 4.52, 0.61, 1.05, 0.64, 0.17)
    for x in [-2.37, 2.37]:
        patch(
            knee, s + "  Knee bolt", steel, x, 2.48, 0.69, 0.69, 1.12, 0.57, 0.2, steps=3, bev=0.076
        )
    joint = host(s, "Knee seal")
    for z in [-2.73, -1.19, 0.35, 1.89, 3.43]:
        band(
            joint,
            s + "  Knee bellows",
            rubber,
            z,
            0.95,
            0.39,
            tilt(24 if s == "R" else 19, -17 if s == "R" else 15),
        )
    shin = host(s, "Shin plate")
    length = shin.data.vertices[-1].co.z
    patch(
        shin,
        s + "  Shin inset",
        bone,
        0,
        length * 0.48,
        5.88,
        length * 0.85,
        0.46,
        -0.43,
        0.95,
        I,
        taper=-0.38,
    )
    patch(
        shin,
        s + "  Shin fairing",
        ivory,
        0,
        length * 0.48,
        5.18,
        length * 0.79,
        0.74,
        0.09,
        0.77,
        I,
        taper=-0.38,
    )
    patch(shin, s + "  Shin slot", web, 0, length * 0.23, 3.19, 0.76, 0.97, 0.46, 0.2)
    for x in [-1.34, 1.34]:
        patch(
            shin,
            s + "  Greave stud",
            steel,
            x,
            length * 0.78,
            0.71,
            0.71,
            0.95,
            0.49,
            0.2,
            steps=3,
            bev=0.07,
        )
    calf = host(s, "Calf")
    side = side_at(calf, (k, 0, 0))
    reach = calf.data.vertices[-1].co.z / 1.08
    patch(
        calf,
        s + "  Calf shell",
        bone,
        0,
        reach * 0.53,
        6.29,
        reach * 0.47,
        0.56,
        -0.61,
        0.94,
        side,
        taper=-0.45,
    )
    patch(calf, s + "  Calf vent", web, 0, reach * 0.53, 0.93, reach * 0.26, 0.84, 0.26, 0.28, side)

    # Rear greaves and extra welt on the lower canvas.
    rearward = side_at(calf, (0, 1, -0.25))
    patch(
        calf,
        s + "  Rear greave",
        bone,
        0,
        reach * 0.565,
        7.18,
        reach * 0.528,
        0.53,
        -0.6,
        1.17,
        rearward,
        taper=-0.37,
    )
    patch(
        calf,
        s + "  Rear greave face",
        ivory,
        0,
        reach * 0.565,
        6.34,
        reach * 0.48,
        0.88,
        0.11,
        0.94,
        rearward,
        taper=-0.37,
    )
    patch(
        calf,
        s + "  Rear greave lock",
        trim,
        0,
        reach * 0.715,
        3.19,
        0.81,
        1.14,
        0.49,
        0.23,
        rearward,
    )
    band(calf, s + "  Ankle welt", canvas, reach * 0.838, 1.25, 0.35)

    # Small asymmetric fabric ridges follow the cloth instead of hard concentric rings.
    def crease(o, z0, amp, phase, width, material):
        vs = []
        fs = []
        count = 72
        tree = trees[o]
        for j, (dz, d) in enumerate(
            [
                (-0.6, -0.54),
                (-0.52, 0.04),
                (-0.27, 0.76),
                (0, 1),
                (0.27, 0.65),
                (0.48, 0.07),
                (0.53, -0.54),
            ]
        ):
            for i in range(count):
                a = 2 * pi * i / count
                r = Vector((cos(a), sin(a), 0))
                w = 0.78 + 0.16 * sin(2 * a + phase) + 0.13 * cos(5 * a - phase)
                z = z0 + amp * (0.74 * cos(a + phase) + 0.32 * sin(3 * a - phase)) + dz * width * w
                hit = tree.ray_cast(Vector((0, 0, z)) + r * 35, -r)[0]
                vs.append(
                    hit
                    + r
                    * (d * (0.32 + 0.235 * cos(2 * a + phase) + 0.108 * sin(5 * a)) if d > 0 else d)
                )
        for j in range(7):
            for i in range(count):
                u = j * count + i
                v = j * count + (i + 1) % count
                fs.append((u, v, (v + count) % len(vs), (u + count) % len(vs)))
        return raised(o, s + "  Fabric crease", material, vs, fs, 0)

    crease(thigh, 17.01 if s == "R" else 16.32, 1.35, 0.46 * k, 2.46, canvas)
    crease(thigh, 14.71 if s == "R" else 14.14, 1.73, 1.21 * k, 1.77, canvas)
    crease(thigh, 5.84, 2.42, 3.07 * k, 3.25, canvas)
    crease(calf, reach * 0.259, 0.96, 1.3 * k, 1.98, canvas)
    # Boot harnesses wrap the instep. Lugs add side relief without changing Z=0.
    boot = host(s, "Boot")
    sole = host(s, "Sole")
    patch(boot, s + "  Toe bumper", trim, 0, 2.99, 9.05, 2.15, 0.59, -0.44, 0.46)
    patch(boot, s + "  Instep strap", bone, 0, 5.65, 8.35, 1.28, 0.57, -0.38, 0.24, bev=0.14)
    patch(boot, s + "  Upper boot strap", ivory, 0, 7.73, 8.27, 1.33, 0.68, -0.38, 0.26)
    patch(boot, s + "  Heel guard", bone, 0, 4.39, 8.15, 4.82, 0.57, -0.4, 0.94, back)
    for a in [-90, 90]:
        patch(boot, s + "  Boot clasp", bone, 0, 6.83, 4.01, 3.17, 0.63, -0.41, 0.61, tilt(0, 0, a))
        patch(
            boot, s + "  Anklet catch", steel, 0, 6.83, 1.59, 1.59, 0.95, 0.25, 0.49, tilt(0, 0, a)
        )
        for j in range(5):
            patch(
                sole,
                s + "  Tread",
                rubber,
                (-3.07 + 3.28 * (j - 2)) * a / 90,
                1.03,
                2.02,
                1.82,
                0.45,
                -0.5,
                0.24,
                tilt(0, 0, a),
                skew=0.32,
                steps=4,
            )
    for a in [0, 180]:
        for i in [-1, 0, 1]:
            patch(
                sole,
                s + "  Toe lug",
                rubber,
                i * 3.14,
                1.03,
                1.91,
                1.79,
                0.47,
                -0.53,
                0.25,
                tilt(0, 0, a),
                steps=4,
            )
bpy.context.view_layer.update()
for name, ob in base.items():
    assert all(
        abs(ob.matrix_world[i][j] - original[ob][i][j]) < 1.0e-5 for i in range(4) for j in range(4)
    ), name

if misses:
    print("Surface edge extensions", misses)


# Display: solid studio shading with material colors, no light/camera clutter.
def studio(sh):
    sh.type = "SOLID"
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl"
    sh.color_type = "MATERIAL"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.curvature_ridge_factor = 0.68
    sh.curvature_valley_factor = 1.13
    sh.cavity_ridge_factor = 0.54
    sh.cavity_valley_factor = 1.18
    sh.show_specular_highlight = True
    sh.show_object_outline = False


studio(scene.display.shading)


def frame(area):
    space = area.spaces.active
    studio(space.shading)
    space.clip_start = 0.05
    space.clip_end = 2500
    ov = space.overlay
    ov.show_overlays = True
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_axis_z = False
    ov.show_ortho_grid = False
    ov.show_cursor = False
    ov.show_relationship_lines = False
    reg = space.region_3d
    reg.view_perspective = "ORTHO"
    reg.view_rotation = Vector((-0.175, 1, -0.083)).to_track_quat("-Z", "Y")
    reg.view_location = (0, 0, 50)
    reg.view_distance = 171


for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        frame(area)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
verts = [
    ev.matrix_world @ v.co
    for ob in scene.objects
    if ob.type == "MESH"
    for ev in [ob.evaluated_get(deps)]
    for v in ev.data.vertices
]
bounds = [(min(p[i] for p in verts), max(p[i] for p in verts)) for i in range(3)]
print("STAGE 2 | Bounds (mm)", bounds, "| Original transforms confirmed:", len(original))
assert abs(bounds[2][0]) < 0.001 and abs(bounds[2][1] - 100) < 0.01
assert len(refs.objects) == 4 and all(o.data.packed_file for o in refs.objects)
if factory:
    script = bpy.data.texts.load(str(ROOT / "Stage_02.py"))
    script.filepath = "//Stage_02.py"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = script
            if area.type == "VIEW_3D" and screen != bpy.context.screen:
                frame(area)
    dest = ROOT / "Astronaut_02.blend"
    n = 2
    while dest.exists():
        dest = ROOT / f"Astronaut_02_v{n:02d}.blend"
        n += 1
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print("New project:", dest)
else:
    print("New scene ready. Use Save As to keep a separate copy.")
