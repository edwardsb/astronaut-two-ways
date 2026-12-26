import sys
from pathlib import Path

import bpy
from mathutils import Vector

assert not bpy.data.filepath and "--factory-startup" in sys.argv
args = sys.argv[sys.argv.index("--") + 1 :]
inp = Path(args[0]).resolve()
scene = bpy.context.scene
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(inp), import_pack_images=True)
objs = [o for o in scene.objects if o.type == "MESH"]
assert objs
bpy.context.view_layer.update()
bb = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector([min(v[i] for v in bb) for i in range(3)])
hi = Vector([max(v[i] for v in bb) for i in range(3)])
extent = max(hi - lo)
center = (lo + hi) * 0.5
print("GLB VALIDATED", inp.stem, sum(len(o.data.polygons) for o in objs), "faces", hi - lo)
for o in objs:
    o.select_set(False)
    o.data.materials.clear()
    o.data.polygons.foreach_set("use_smooth", b"\x01" * len(o.data.polygons))


def studio(sh):
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl"
    sh.color_type = "SINGLE"
    sh.single_color = (0.68, 0.71, 0.75)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.curvature_ridge_factor = 0.42
    sh.curvature_valley_factor = 0.79
    sh.cavity_ridge_factor = 0.38
    sh.cavity_valley_factor = 1.4


for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.overlay.show_overlays = False
        studio(space.shading)
        reg = space.region_3d
        reg.view_location = center
        reg.view_perspective = "ORTHO"
        reg.view_distance = extent * 1.67
        reg.view_rotation = Vector((0, 1, -0.025)).to_track_quat("-Z", "Y")
scene.name = inp.stem
if "--preview" in args:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 672
    scene.render.resolution_y = 928
    scene.display.render_aa = "8"
    scene.world.color = (0.085, 0.107, 0.138)
    studio(scene.display.shading)
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("Preview", bpy.data.cameras.new("Preview"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = extent * 1.1
    for name, d in [
        ("Front", (0, 1, 0)),
        ("Back", (0, -1, 0)),
        ("Left", (-1, 0, 0)),
        ("Right", (1, 0, 0)),
    ]:
        cam.location = center - Vector(d) * extent * 3
        cam.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(inp.parent / (inp.stem + name + ".png"))
        bpy.ops.render.render(write_still=True)
