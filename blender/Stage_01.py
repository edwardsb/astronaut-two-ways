"""Astronaut | 01 - pose and primary volumes only | Blender 5.3.
In a new Blender instance, open this file from Scripting and Run Script.
Or: blender --background --factory-startup --python-exit-code 1 --python Stage_01.py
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
            f"Keep the References folder beside Stage_01.py. Missing {source(view)}"
        )

# One Blender coordinate unit represents 1 mm. X is screen right in front view,
# the visor points toward -Y, and +Z points up. L and R name the wearer's limbs.
factory = bpy.app.background and "--factory-startup" in sys.argv and not bpy.data.filepath
old_scene = bpy.context.scene
scene = bpy.data.scenes.new("Astronaut | 01  Pose review")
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
scene["Review"] = "Pose study only. Separate overlapping masses. No unions, base or STL."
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
glass = mat("Bronze visor", (0.46, 0.21, 0.054), 0.72, 0.21)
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


# Helmet, visor and neck are intentionally simple intersecting volumes.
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
    reg.view_rotation = Vector((0.255, 1, -0.108)).to_track_quat("-Z", "Y")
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
print("STAGE 1 | Bounds (mm)", bounds)
assert abs(bounds[2][0]) < 0.001 and abs(bounds[2][1] - 100) < 0.01
assert len(refs.objects) == 4 and all(o.data.packed_file for o in refs.objects)
if factory:
    script = bpy.data.texts.load(str(ROOT / "Stage_01.py"))
    script.filepath = "//Stage_01.py"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = script
            if area.type == "VIEW_3D" and screen != bpy.context.screen:
                frame(area)
    dest = ROOT / "Astronaut_01.blend"
    n = 2
    while dest.exists():
        dest = ROOT / f"Astronaut_01_v{n:02d}.blend"
        n += 1
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print("New project:", dest)
else:
    print("New scene ready. Use Save As to keep a separate copy.")
