# One astronaut, two ways

We gave ourselves a family project. Could we turn a picture of a space suit into a **100 mm figure** we could print in one piece? We ended up building the astronaut twice. The clearest difference is in the knees.

![Equal-height front view. The Blender model has broad armor and a smooth visor. The Pixal3D version has a leaner silhouette and folded fabric.](docs/images/front.png)

**Left · Hand-built in Blender** &nbsp; “By hand” involved some AI hands. We made the design calls and reviewed the pose and proportions. Codex wrote Python to place and shape individual parts in Blender.

**Right · Four views into Pixal3D** &nbsp; We ran image-to-3D inference locally, inspected the resulting mesh and changed just the bottoms of the boots for printing.

[See the side](docs/images/right.png) · [Back](docs/images/back.png) · [Other side](docs/images/left.png) · [Three-quarter view](docs/images/three-quarter.png)

## Pick a starting point

| I want to… | Hand-built | Pixal3D |
|---|---|---|
| Print the 100 mm figure | [STL · 30 MB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Hand-built-100mm.stl) | [STL · 82 MB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-100mm.stl) |
| Edit it in Blender | [Blender project · 25 MB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Hand-built-100mm.blend) | [Blender project · 101 MB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-100mm.blend) |
| Slice for a Bambu P2S | [0.12 mm project](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Hand-built-P2S-0.12mm.3mf) | [0.12 mm project](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-P2S-0.12mm.3mf) · [0.08 mm project](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-P2S-0.08mm.3mf) |
| Rebuild from scratch | [Blender stages](docs/blender.md) | [Local 3D Studio](docs/studio.md) |

The [release](https://github.com/edwardsb/astronaut-two-ways/releases/tag/v1.0.0) also includes the raw GLBs and checksums. Direct downloads work without Git, AI weights or a generation service. For printing, start with the STL or open a 3MF **as a project**. Check your nozzle, material and plate before slicing. We verified the digital slices. We haven't tested a physical print.

## 1 · Get the stance right

![The original four views, ordered front, right, left and back](docs/images/references.png)

We asked ChatGPT for a rescue astronaut bracing against a blast. The asymmetry did a lot of work. The two white stripes belong on the astronaut’s **left** shoulder. The **right** fist is raised. If those trade places, check the side views before spending time on details.

[Front](blender/References/Astronaut-Front.png) · [Right](blender/References/Astronaut-Right.png) · [Left](blender/References/Astronaut-Left.png) · [Back](blender/References/Astronaut-Back.png) · [All four prompts, in generation order](docs/prompts.txt)

Each image came from a separate generation. Even with earlier views attached, the boots and pack shifted a little. We used the front for width, the right profile for depth, and the helmet and belt as alignment landmarks.

## 2 · Build the suit piece by piece

| Pose | Armor and fabric | Life-support pack |
|---|---|---|
| ![Pose blockout](docs/images/pose-review.png) | ![Refined suit](docs/images/suit-review.png) | ![Rear details](docs/images/pack-review.png) |

At the first review, the fist was a mitten and the chest control was a blank plate. A change to the lean was still cheap. After the stance felt right we added glove segments, seals, buckles, vents, kneepads and boot tread. The detailed scene ended up with **377 mesh objects**. We kept those editable and fused a separate print copy.

[Follow the three Blender stages and rebuild the comparison →](docs/blender.md)

## 3 · See what one picture leaves out

A detailed Meshy preview made us curious about local reconstruction. We wanted to keep the results and rerun the experiment without another subscription. First we tried **TRELLIS.2** with just the front picture. Then we gave **Pixal3D** all four views. Both used Fine 1024 and the same seed.

![Single-view TRELLIS.2 and four-view Pixal3D from the side. Notice the rear knee and backpack.](docs/images/inference-right.png)

Look at the boot on the left of each silhouette. TRELLIS.2 tucked the knee under the body. Pixal3D kept the long stride and the forearm closer to horizontal. From the [back](docs/images/inference-back.png), the single-view model invented cylinders on the pack. The [front](docs/images/inference-front.png) hides most of that difference.

We changed both the network and the number of images. This shows what happened with these two workflows on one subject. It doesn't isolate the effect of extra views.

[Recreate the local single-view and multi-view runs →](docs/studio.md)

## 4 · Make both boots touch the bed

The generated mesh already had one closed surface. Its lowest vertex touched the ground, but much of one sole was still in the air. The first trim left a tiny sealed pocket under a boot. A second pass fixed it by changing just the bottom 6 mm. The helmet, gloves and cloth folds stayed intact.

| Final STL | Dimensions in mm | Triangles | Flat contact |
|---|---|---:|---:|
| Hand-built | 57.65 × 61.19 × 100 | 609,918 | 354 mm² |
| Pixal3D | 56.37 × 62.09 × 100 | 1,647,392 | 277 mm² |

Both figures stand on two flat soles without a base. Both passed the single-shell checks and Bambu Studio reported zero repairs. The faster Pixal3D slice saved about 73 minutes at exactly the same height.

[Print settings, supports, time estimates and audit commands →](docs/printing.md)

## What we ran

| Component | Our setup |
|---|---|
| Desktop | Windows 11, AMD Ryzen 9 9900X, 32 GB RAM |
| GPU | Radeon RX 9060 XT, 16 GB VRAM, gfx1200 |
| Modeling | Blender 5.3.1 with its built-in Python API |
| Local inference | Python 3.12.10, ComfyUI 0.50.0, PyTorch 2.13.0 + ROCm 10.1.0 |
| Slicing | Bambu Studio 02.09.02.65, P2S, 0.4 mm nozzle, Bambu PLA Basic, textured PEI |

These are the versions we used. The Blender rebuild and downloadable models don't require the AMD or ComfyUI setup.

## Get the source

The two editable Blender scenes use [Git LFS](https://git-lfs.com/). The reference images, walkthrough, Python scripts and skill live in ordinary Git.

~~~sh
git lfs install
git clone https://github.com/edwardsb/astronaut-two-ways.git
cd astronaut-two-ways
git lfs pull
~~~

If a .blend opens as a tiny text pointer, use the direct download above. For just the scripts, prompts and images, [download the source ZIP](https://github.com/edwardsb/astronaut-two-ways/archive/refs/heads/main.zip).

### Optional Codex skill

Review [local-figure-print](skills/local-figure-print/SKILL.md), then copy the entire [skill folder](skills/local-figure-print) into your Codex skills directory, usually `~/.codex/skills/`. Keep its scripts and agents subfolders. In a fresh session, try this request.

> Use $local-figure-print to inspect these four views, prepare a 100 mm single-piece figure, and verify the slice for my printer. Stop before printing.

The skill works with an existing GLB too. Supply your own tools and printer profile. No printer connection is needed.
