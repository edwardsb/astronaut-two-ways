---
name: local-figure-print
description: Turn reference images or a local 3D sculpt into a static printable miniature. Compare single-view TRELLIS.2 and multi-view Pixal3D, preserve detail in Blender, verify STL geometry and inspect slicer results. Use the optional P2S recipe only for compatible hardware.
---

# Local figure print

Start at the requested stage. Respect explicit review pauses. Use the selected source and preserve originals and open scenes. Keep a separate output directory for each attempt. Stop at digital verification. Do not send a job to a printer.

## Find the tools

Resolve the scripts directory relative to this file. Discover Blender, the slicer and available Python environments from the user's setup or PATH. Use Blender's own Python for bpy. The other helpers take Python 3.11+ and paths supplied by the caller. Use a clean Blender background process with factory settings, auto-execution disabled and a nonzero Python error exit code. Never clear an interactive scene.

If using the companion [astronaut project](https://github.com/edwardsb/astronaut-two-ways), locate its studio directory separately. The skill also works with an existing upright GLB and no inference engine. No local installation name, account or particular GPU is required by the skill.

## Choose inputs and geometry

1. Inspect the same subject across all images. Record handedness, asymmetrical details, lens and pose disagreements. For an orthographic turnaround, use the front for width and silhouette and a clear side for depth. Ask before major unrequested design changes.
2. For a single image, try a local single-view pipeline. Treat the back as inferred. For a front plus consistent additional angles, use a multi-view model with separate slots. In the companion Pixal3D rig, left means the subject's left side, facing image left. Check mask edges, subject scale and framing in each image. Keep imagery local unless the user chooses another workflow.
3. Compare candidates in the same pose, scale, lighting and camera angles. Match the seed and detail setting when applicable. Inspect hands, joint clearance, soles, rear gear and thin protrusions. Verify which details exist in geometry. Color alone will not survive STL export.

## Make a print copy

Set the target height in millimeters. Inspect connected components, normals, closed edges, wall thickness, balance and build-plane contact. Preserve dense, sound geometry. Repair local problems first. Fuse only intended overlaps, remove debris only after identification, and compare any global remesh against the original. For a requested one-piece figure, audit the final export as one shell.

For a single closed, upright mesh with simple static transforms, run these commands with paths resolved for the host. Substitute the variables first. Use a fresh extensionless STEM. The prepared blend retains a hidden source. The binary STL uses millimeters.

~~~sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$SCRIPTS/prepare.py" -- "$GLB" "$STEM" --height "$MM"
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$SCRIPTS/audit.py" -- "$MM" "$STEM.stl"
~~~

By default only the lowest point reaches Z=0. Inspect the actual footprint. For two separate boots on opposite sides of X=0, optionally append `--sole-profile FILE.json` to preparation. Measure the lower surface after scaling and centering in XY. The JSON keys are `fade_mm`, `negative_x` and `positive_x`. Each side contains ascending [Y in mm, downward offset in mm] pairs. The correction fades out above the sole and the helper caps cuts at Z=0. Never reuse a measured profile on an unrelated model, scale or seed. Check for slivers and extra shells. Use custom leveling or a base if the stance demands it.

Require a passing audit for the exact delivered STL. Check the height, positive volume, paired edges, connectivity, manifold vertices, face winding and detected nonadjacent triangle intersections. Boot estimates split at X=0 and may be meaningless for other stances. Confirm adequate contact and stability separately. An audit does not establish printability on its own.

## Slice and review

Use the intended printer, plate, material and nozzle. If unknown, label assumptions. Test layer height against detail and time, keep supports accessible and inspect delicate features by layer. Use the user's slicer directly where appropriate. These optional scripts target Bambu Studio and one upright model on a P2S, 0.4 mm nozzle, Basic PLA and textured PEI. They were tested on Windows. For another printer, use its native profile instead.

~~~sh
python "$SCRIPTS/p2s.py" "$STEM.stl" "$JOB" --bambu "$BAMBU" --layer 0.12 --angle 25
python "$SCRIPTS/paths.py" "$JOB/check.3mf" "$JOB/supports.png"
python "$SCRIPTS/paths.py" "$JOB/check.3mf" "$JOB/part.png" --part
~~~

Use a new JOB directory. Supply the executable and, if needed, `--profiles` pointing to the BBL profile directory. Inspect any warnings, height, repairs, first layer, support interface paths and time and material totals. Include both component and build transforms in 3MF measurements. The preview helper needs NumPy and Pillow 10.1+ and projects Bambu relative extrusion paths. It omits infill and inner walls. Check doubtful areas in the slicer's layer preview.

Provide the editable source, audited STL, relevant previews and an editable project with the selected settings. For this helper, distribute project.3mf and keep check.3mf as scratch. Report limitations, potential loss of fine features and support cleanup. Distinguish a digital slice from physical testing.
