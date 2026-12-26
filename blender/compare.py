import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

assert "--factory-startup" in sys.argv and not bpy.data.filepath
assert bpy.app.background
args = sys.argv[sys.argv.index("--") + 1 :]
if len(args) != 3:
    raise SystemExit("Pass hand-built STL, Pixal3D STL, then a fresh output directory.")
out = Path(args[2]).resolve()
out.mkdir(parents=True, exist_ok=False)
scene = bpy.context.scene
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene.name = "Astronauts  |  100 mm"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"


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


models = []
for x, name, title, rel in [
    (-39, "Hand-built", "Hand-built", args[0]),
    (39, "Pixal3D", "Pixal3D", args[1]),
]:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.stl_import(filepath=str(Path(rel).resolve()), use_scene_unit=False)
    bpy.context.view_layer.update()
    (obj,) = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    obj.name = title
    obj.data.name = title
    obj.data.materials.clear()
    obj.data.polygons.foreach_set("use_smooth", b"\x01" * len(obj.data.polygons))
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector([min(v[i] for v in bb) for i in range(3)])
    hi = Vector([max(v[i] for v in bb) for i in range(3)])
    off = (lo + hi) * 0.5
    off.z = lo.z
    assert abs(hi.z - lo.z - 100) < 0.001 and abs(lo.z) < 0.001
    obj.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Translation(-off) @ obj.matrix_world
    models.append((obj, obj.matrix_world.copy(), x))
    print(title, len(obj.data.polygons), hi - lo)
    curve = bpy.data.curves.new(title, "FONT")
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.body = title
    curve.size = 5.5
    curve.extrude = 0.09
    ob = bpy.data.objects.new("Label | " + name, curve)
    scene.collection.objects.link(ob)
    ob.location = (x, 0, 107)
    ob.rotation_euler.x = math.pi / 2
    ob.hide_select = True
    obj.select_set(False)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.overlay.show_overlays = False
        studio(space.shading)
        reg = space.region_3d
        reg.view_location = Vector((0, 0, 54))
        reg.view_perspective = "ORTHO"
        space.lens = 50
        reg.view_distance = 160.0
        space.shading.background_type = "WORLD"
        reg.view_rotation = Vector((0, 1, 0)).to_track_quat("-Z", "Y")
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_percentage = 100
scene.render.resolution_x = 1680
scene.render.resolution_y = 1200
scene.display.render_aa = "16"
scene.world.color = (0.036, 0.054, 0.083)
studio(scene.display.shading)
scene.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("Front comparison", bpy.data.cameras.new("Ortho"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 168
cam.location = (0, -400, 54)
cam.rotation_euler = (math.pi / 2, 0, 0)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Hand-built-vs-Pixal3D.blend"), compress=True)
for angle, title in [
    (0, "Front"),
    (180, "Back"),
    (90, "Right"),
    (-90, "Left"),
    (36, "Three-quarter"),
]:
    for obj, matrix, x in models:
        t = Matrix.Translation((x, 0, 0))
        obj.matrix_world = t @ Matrix.Rotation(math.radians(angle), 4, "Z") @ t.inverted() @ matrix
    scene.render.filepath = str(out / (title + ".png"))
    bpy.ops.render.render(write_still=True)
