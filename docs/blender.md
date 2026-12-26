# Building the astronaut in Blender

[Walkthrough](../README.md) · [Local inference](studio.md) · [Print checks](printing.md)

We wanted to be able to say “move the fist” or “make that buckle bigger” without regenerating the entire astronaut. Each part started as a named piece of geometry. The scripts use Blender's own Python API. No server, AI model or add-on is needed to rebuild this version.

## The three reviews

1. **[Stage 1](../blender/Stage_01.py) — silhouette.** We aligned full-body images with the axis views, planted the boots and blocked out 43 primary forms. The visor faces −Y. Z is up. One Blender coordinate unit represents one millimeter. In the scene use Numpad 1 or 3 for front or side, and Ctrl with either for the opposite view. Enable overlays for the references.
2. **[Stage 2](../blender/Stage_02.py) — construction.** The script recreates the original pose and checks that the primary transforms survive detailing. Rings and layered armor give the helmet its silhouette. Ribs, separate glove segments and buckles carry detail at miniature scale. This scene has 377 meshes. They overlap and are intended for editing.
3. **[Stage 3](../blender/Stage_03.py) — a solid copy.** We sampled the round shells more finely, gave tiny fittings more material, and fitted a hidden mount to close narrow gaps behind the shoulders. We combined the meshes, voxelized at 0.095 mm, smoothed, then reduced toward 610,000 triangles. The script checks for leftover islands and local folding. This is a custom recipe for these exact parts.

![Hand-built suit with articulated-looking but fixed gloves](images/suit-review.png)

## Run it

Start from the repository root. These examples use PowerShell and Blender 5.3.1. Put Blender on PATH or replace the executable variable with a full path. Each invocation starts its own background process. Check the exit code after each command and stop on an error.

~~~powershell
$blender = 'blender'
$bg = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @bg --python blender/Stage_01.py
& $blender @bg --python blender/Stage_02.py
& $blender @bg blender/Astronaut_02.blend --python blender/Stage_03.py
& $blender @bg --python skills/local-figure-print/scripts/audit.py -- 100 blender/Hand-built-100mm.stl
~~~

Open the resulting `blender/Astronaut_01.blend` and `Astronaut_02.blend` between steps for the same review pauses. Stage 2 is self-contained. Edits you make in stage 1 won't propagate automatically. Stage 3 reads the saved stage 2 project and expects the original part count and names. If you change the construction, adapt those assumptions and check the result.

On reruns the scripts keep existing exports and add version suffixes. Use the actual paths printed in the console, especially the stage 2 file and the STL. The final scene shows the fused print object. Hide PRINT and enable the source collections to explore individual parts. All four images are packed.

## Compare at exactly the same size

Download the [hand-built STL](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Hand-built-100mm.stl) and [Pixal3D STL](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-100mm.stl) to a folder named `downloads` at the repository root. Run this in the same shell.

~~~powershell
& $blender @bg --python blender/compare.py -- downloads/Hand-built-100mm.stl downloads/Pixal3D-100mm.stl build/comparison
~~~

Use a fresh output directory. The script checks both heights, keeps the meshes separate, saves a labeled Blender scene and renders five matching views. A working Blender Workbench graphics context is needed for the images. Use the individual print meshes for slicing.

![Comparison from an angle showing both fists, tread and armor](images/three-quarter.png)
