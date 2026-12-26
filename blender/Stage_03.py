"""Fuse the saved Astronaut_02.blend in a separate Blender process. See docs/blender.md."""

GRID = 0.095
GOAL = 610000
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

scene = bpy.context.scene
start = time.perf_counter()


def log(*a):
    print(f"{time.perf_counter() - start:.1f}s", *a, flush=True)


source = [o for o in scene.objects if o.type == "MESH"]
assert len(source) == 377, "Use the unmerged stage 2 file"
dg = bpy.context.evaluated_depsgraph_get()
# Smooth broad shells before voxel capture, retaining their bounding boxes.
# Apply only to temporary copies, leaving approved control cages unchanged.
subdiv = {}
for o in source:
    if o.name in (
        "Pressure helmet",
        "Visor volume",
        "Visor surround",
        "Ceramic face port",
        "Visor seal",
        "Chest shell",
        "Neck opening",
        "Collar volume",
        "Pelvis and seat",
        "Life support volume",
    ) or any(
        o.name.endswith("  " + s)
        for s in (
            "Thigh",
            "Calf",
            "Upper arm",
            "Boot",
            "Shoulder guard",
            "Gauntlet",
            "Knee shield",
            "Knee seal",
            "Shin plate",
            "Closed glove",
            "Elbow",
        )
    ):
        ev = o.evaluated_get(dg)
        box = np.array(ev.bound_box)
        subdiv[o] = (box.min(0), box.max(0))
extra = {}
for o in subdiv:
    mod = o.modifiers.new("Temporary surface sampling", "SUBSURF")
    mod.levels = 2 if len(o.modifiers) == 1 else 1
    extra[o] = mod
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
mesh = bpy.data.meshes.new("Astronaut | fused surface")
bm = bmesh.new()
for o in source:
    host = o.evaluated_get(dg)
    temp = host.to_mesh()
    if o in subdiv:
        low, high = subdiv[o]
        xyz = np.empty(len(temp.vertices) * 3, np.float32)
        temp.vertices.foreach_get("co", xyz)
        pts = xyz.reshape(-1, 3)
        pts[:] = low + (pts - pts.min(0)) * ((high - low) / np.ptp(pts, axis=0))
        temp.vertices.foreach_set("co", xyz)
        temp.update()
    # Strengthen the small applied details on the print copy only.
    # Preserve the seating surface, overlap and the centers of the limbs.
    name = o.name
    if any(
        x in name
        for x in (
            "Oxygen readout",
            "Pack light",
            "Pack indicator",
            "Regulator lamp",
            "Knee bolt",
            "Shoulder rivet",
            "Greave stud",
            "Pocket snap",
            "Brow catch",
        )
    ):
        for vert in temp.vertices:
            vert.co *= 1.19
    elif any(
        x in name for x in ("Twin white bands", "Wrist flange", "Knee bellows", "Torso bellows")
    ):
        for vert in temp.vertices:
            vert.co.x *= 1.021
            vert.co.y *= 1.021
    elif "vane" in name or "Shin slot" in name or "Lower chest lock" in name:
        for vert in temp.vertices:
            vert.co *= 1.052
    temp.transform(host.matrix_world)
    bm.from_mesh(temp)
    host.to_mesh_clear()
for o, mod in extra.items():
    o.modifiers.remove(mod)
# A buried, rounded mounting block closes thin slots behind the shoulders.
# The curved yoke bridges the pack into the neck ring. Neither alters the pose.
from mathutils import Matrix

mount = bmesh.new()
bmesh.ops.create_cube(mount, size=2)
bmesh.ops.scale(mount, vec=(11.36, 3.21, 8.95), verts=list(mount.verts))
bmesh.ops.bevel(mount, geom=list(mount.edges), offset=1.65, segments=5, affect="EDGES")
bmesh.ops.translate(mount, vec=(0, 3.63, 73.32), verts=list(mount.verts))
for center, radii in [
    ((0, 2.07, 80.87), (8.4, 4.4, 2.82)),
    ((14.94, 3.16, 62.8), (0.52, 0.52, 0.52)),
]:
    bmesh.ops.create_uvsphere(
        mount,
        u_segments=48,
        v_segments=24,
        radius=1,
        matrix=Matrix.Translation(center) @ Matrix.Diagonal(Vector((*radii, 1))),
    )
temp = bpy.data.meshes.new("Support core")
mount.to_mesh(temp)
mount.free()
bm.from_mesh(temp)
bpy.data.meshes.remove(temp)
bm.to_mesh(mesh)
bm.free()
log("Input", len(mesh.vertices), len(mesh.polygons))
col = bpy.data.collections.new("PRINT    |    100 mm")
scene.collection.children.link(col)
obj = bpy.data.objects.new("Astronaut | 100 mm", mesh)
col.objects.link(obj)
for c in scene.collection.children:
    if c != col and not c.name.startswith("07"):
        c.hide_viewport = c.hide_render = True
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
mesh.remesh_voxel_size = GRID
mesh.remesh_voxel_adaptivity = 0
mesh.use_remesh_preserve_volume = False
mesh.use_remesh_fix_poles = False
mesh.use_remesh_preserve_attributes = False
bpy.ops.object.voxel_remesh()
log("Fused", len(mesh.vertices), len(mesh.polygons))


def apply(t, **settings):
    mod = obj.modifiers.new(t, t)
    for k, v in settings.items():
        setattr(mod, k, v)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    log(t, len(mesh.vertices), len(mesh.polygons))


apply("SMOOTH", factor=0.58, iterations=4)
apply(
    "DECIMATE",
    ratio=min(0.97, GOAL / max(1, 2 * len(mesh.polygons))),
    use_collapse_triangulate=True,
)


# Label edge-connected surfaces and remove microscopic enclosed voids only.
def clean_surface():
    ed = np.empty(2 * len(mesh.edges), np.int32)
    mesh.edges.foreach_get("vertices", ed)
    a, b = ed[::2], ed[1::2]
    labels = np.arange(len(mesh.vertices), dtype=np.int32)
    while True:
        old = labels.copy()
        np.minimum.at(labels, a, labels[b])
        np.minimum.at(labels, b, labels[a])
        labels = labels[labels]
        if np.array_equal(labels, old):
            break
    root, n = np.unique(labels, return_counts=True)
    log("Shell vertex counts", sorted(n.tolist(), reverse=True)[:12])
    if len(root) > 1:
        mask = labels != root[np.argmax(n)]
        assert mask.sum() < len(labels) * 0.005, (
            "A substantial part is disconnected. Inspect the input."
        )
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        out = [bm.verts[int(i)] for i in np.flatnonzero(mask)]
        bmesh.ops.delete(bm, geom=out, context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()


clean_surface()
# Use an exact ground plane, keeping full tread height and the helmet at Z=100.
co = np.empty(3 * len(mesh.vertices), np.float32)
mesh.vertices.foreach_get("co", co)
z = co[2::3]
z[z < 0.049] = 0.0
z[:] = (z / z.max()) * 100.0
mesh.vertices.foreach_set("co", co)
mesh.update()
log(
    "Master",
    len(mesh.vertices),
    len(mesh.edges),
    len(mesh.polygons),
    "Euler",
    len(mesh.vertices) - len(mesh.edges) + len(mesh.polygons),
)

# Catch any very local folding introduced by triangle reduction.
from mathutils.bvhtree import BVHTree


def crossings(bm):
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bvh = BVHTree.FromBMesh(bm)
    return [
        (i, j)
        for i, j in bvh.overlap(bvh)
        if i < j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)
    ]


bm = bmesh.new()
bm.from_mesh(mesh)
for _ in range(7):
    pairs = crossings(bm)
    log("Intersecting triangle pairs", len(pairs))
    if not pairs:
        break
    vs = {v for pair in pairs for i in pair for v in bm.faces[i].verts}
    vs.update([e.other_vert(v) for v in list(vs) for e in v.link_edges])
    for j in range(3):
        bmesh.ops.smooth_vert(
            bm, verts=list(vs), factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True
        )
else:
    raise RuntimeError("Check triangle intersections before export")
assert all(v.is_manifold for v in bm.verts)
assert all(e.is_contiguous for e in bm.edges)
assert all(f.calc_area() > 1e-9 and len(f.verts) == 3 for f in bm.faces)
assert bm.calc_volume(signed=True) > 0
log("Solid volume mm^3", bm.calc_volume())
bm.to_mesh(mesh)
bm.free()
mesh.update()
assert len(mesh.vertices) - len(mesh.edges) + len(mesh.polygons) == 2, "Review the fused surface."
assert (
    abs(min(v.co.z for v in mesh.vertices)) < 0.00001
    and abs(max(v.co.z for v in mesh.vertices) - 100.0) < 0.00001
)
m = bpy.data.materials.new("Porcelain | single filament preview")
m.diffuse_color = (0.7, 0.73, 0.78, 1)
m.roughness = 0.6
mesh.materials.append(m)
mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
scene.name = "Astronaut | 03  Print master"
scene["Review"] = (
    "Print only the fused object in PRINT. Hidden source collections and four packed reference views are retained."
)
obj["Height mm"] = 100.0
obj["Build plane"] = "Z=0, both soles"
obj["Resolution mm"] = GRID
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"
bpy.context.view_layer.update()
dest = Path(bpy.data.filepath).parent
assert Path(bpy.data.filepath).name.startswith("Astronaut_02"), (
    "Please open the saved stage 2 project."
)
n = 1
while True:
    suffix = "" if n == 1 else f"_v{n:02d}"
    stl = dest / ("Hand-built-100mm" + suffix + ".stl")
    blend = dest / ("Astronaut_03" + suffix + ".blend")
    if not stl.exists() and not blend.exists():
        break
    n += 1
if (dest / "Stage_03.py").is_file():
    script = bpy.data.texts.load(str(dest / "Stage_03.py"))
    script.filepath = "//Stage_03.py"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = script
assert list(bpy.context.selected_objects) == [obj]
bpy.ops.wm.stl_export(
    filepath=str(stl),
    export_selected_objects=True,
    use_scene_unit=False,
    ascii_format=False,
    global_scale=1,
)
obj.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True, check_existing=True)
log("Saved", blend, stl)
