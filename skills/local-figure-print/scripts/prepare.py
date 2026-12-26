"""Prepare an upright closed GLB using Blender 5 in factory background mode."""

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

assert bpy.app.background and "--factory-startup" in sys.argv and not bpy.data.filepath
p = argparse.ArgumentParser()
p.add_argument("glb", type=Path)
p.add_argument("output", type=Path, help="New base name for .blend and .stl")
p.add_argument("--height", type=float, required=True)
p.add_argument("--sole-profile", type=Path, help="Optional measured sole correction JSON")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
assert a.height > 0
out = a.output.resolve()
stl = out.with_suffix(".stl")
blend = out.with_suffix(".blend")
assert not stl.exists() and not blend.exists(), "Use a new output name"
out.parent.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
for o in list(scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(a.glb.resolve()), import_pack_images=True)
bpy.context.view_layer.update()
meshes = [o for o in scene.objects if o.type == "MESH"]
assert len(meshes) == 1, "Inspect and join intended parts first"
source = meshes[0]
source.name = "SOURCE | original GLB"
m = source.data.copy()
m.transform(source.matrix_world)
m.materials.clear()
m.name = "Print surface"
obj = bpy.data.objects.new(out.name, m)
scene.collection.objects.link(obj)
source.select_set(False)
source.hide_set(True)
source.hide_render = True
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
v = np.empty(len(m.vertices) * 3, "f")
m.vertices.foreach_get("co", v)
v = v.reshape(-1, 3)
center = (v.min(0) + v.max(0)) * 0.5
center[2] = v[:, 2].min()
scale = a.height / np.ptp(v[:, 2])
v[:] = (v - center) * scale
source.matrix_world = (
    Matrix.Scale(float(scale), 4) @ Matrix.Translation(-Vector(center)) @ source.matrix_world
)
print("Initial bounds", v.min(0), v.max(0))
x, y, z = v.T
if a.sole_profile:
    cfg = json.loads(a.sole_profile.read_text(encoding="utf8"))
    limit = cfg["fade_mm"]
    assert 0 < limit < a.height * 0.25
    # Measured bottom height along y for each boot. Positive values lower the sole.
    offset = np.zeros(len(z))
    for side, sign in [("negative_x", -1), ("positive_x", 1)]:
        ys, drop = np.asarray(cfg[side]).T
        assert np.all(np.diff(ys) > 0) and min(drop) >= 0 and max(drop) < limit
        mask = (x * sign > 0) & (z < limit)
        offset[mask] = np.interp(y[mask], ys, drop)
    f = np.clip((limit - z) / (limit * 0.8), 0, 1)
    z -= offset * f * f * (3 - 2 * f)
    assert z.min() < 0
m.vertices.foreach_set("co", v.ravel())
m.update()
bm = bmesh.new()
bm.from_mesh(m)
assert all(e.is_manifold and e.is_contiguous for e in bm.edges), "Repair source before trimming"
if a.sole_profile:
    # Intersect the measured sole band with the build plane, leaving other triangles intact.
    geom = [v for v in bm.verts if v.co.z < 0.5]
    geom.extend(e for e in bm.edges if min(e.verts[0].co.z, e.verts[1].co.z) < 0.5)
    geom.extend(f for f in bm.faces if any(v.co.z < 0.5 for v in f.verts))
    bmesh.ops.bisect_plane(
        bm, geom=geom, dist=1e-6, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True
    )
    del geom
    rim = [e for e in bm.edges if e.is_boundary]
    assert rim
    for e in rim:
        for vertex in e.verts:
            assert abs(vertex.co.z) < 0.0001
            vertex.co.z = 0
    bmesh.ops.remove_doubles(bm, verts=list({v for e in rim for v in e.verts}), dist=0.003)
    rim = [e for e in bm.edges if e.is_boundary]
    caps = bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]
    print("Sole caps", len(caps), [round(f.calc_area(), 3) for f in caps][:30])
    bmesh.ops.triangulate(bm, faces=caps, ngon_method="BEAUTY")
ngons = [f for f in bm.faces if len(f.verts) > 3]
if ngons:
    bmesh.ops.triangulate(bm, faces=ngons, ngon_method="BEAUTY")
bm.normal_update()
assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
assert all(v.is_manifold for v in bm.verts)
bm.to_mesh(m)
bm.free()
m.update()
m.polygons.foreach_set("use_smooth", b"\x01" * len(m.polygons))
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"
bpy.context.view_layer.update()
print("Final", len(m.polygons), obj.dimensions, flush=True)
assert abs(obj.dimensions.z - a.height) < 0.001
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.overlay.show_overlays = False
        space.shading.light = "STUDIO"
        space.shading.studio_light = "paint.sl"
        space.shading.show_cavity = True
        space.shading.cavity_type = "BOTH"
        reg = space.region_3d
        reg.view_perspective = "ORTHO"
        reg.view_rotation = Vector((0.28, 1, -0.08)).to_track_quat("-Z", "Y")
        reg.view_location = Vector((0, 0, a.height / 2))
        reg.view_distance = a.height * 1.65
bpy.ops.wm.stl_export(filepath=str(stl), export_selected_objects=True, use_scene_unit=False)
bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
