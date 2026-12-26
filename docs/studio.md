# Running the local 3D experiment

[Walkthrough](../README.md) · [Blender build](blender.md) · [Print checks](printing.md)

If you just want to inspect the shapes, get the [TRELLIS.2 GLB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/TRELLIS-2-Fine.glb) and [Pixal3D GLB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-Fine.glb) and import them into Blender. These are untextured sculpts in model units. For a 100 mm print use the STLs.

## Why we tried it

We wanted to see how close we could get to a commercial image-to-3D preview while running on a Radeon desktop. Our first working setup ran a single front image through TRELLIS.2. We kept that mode and added Pixal3D for two to four angles. Both use native ComfyUI nodes and the same shape decoder. Using the existing decoder saved a second download.

The [desktop app](../studio/studio.py) wraps the [same engine](../studio/engine.py) as the CLI. It starts a private ComfyUI process on an ephemeral loopback port, with custom nodes disabled and offline mode enabled. It doesn't connect to an already running server. Start with a dedicated checkout. Close the app between runs if memory is tight.

## 1 · Set up a local ComfyUI environment

Examples below use Windows PowerShell, from the repository root. We used Python 3.12.10 and [this ComfyUI revision](https://github.com/Comfy-Org/ComfyUI/tree/42fcf290e59d10fc02f0ffeda9a2be8232402b88). If you already have a suitable checkout, set COMFYUI_ROOT to its directory, use its environment's Python and skip installation. The portable copy has no fixed GPU name or drive letter.

~~~powershell
git clone https://github.com/Comfy-Org/ComfyUI.git studio/ComfyUI
git -C studio/ComfyUI checkout 42fcf290e59d10fc02f0ffeda9a2be8232402b88
py -3.12 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$env:COMFYUI_ROOT = (Resolve-Path studio/ComfyUI).Path
$env:BLENDER_BIN = 'blender'   # or set the full executable path
~~~

Install PyTorch and torchvision for your GPU **before** installing ComfyUI requirements. Follow [ComfyUI's installation notes](https://github.com/Comfy-Org/ComfyUI#installing) and the [PyTorch selector](https://pytorch.org/get-started/locally/) for your system. On AMD check the [ROCm documentation](https://rocm.docs.amd.com/) for your exact OS, card and driver. Our [environment snapshot](../studio/environment.txt) records what worked here. It includes AMD-specific packages.

<details>
<summary>Our exact Windows RX 9060 XT package choices</summary>

This was a gfx1200 GPU. The AMD wheel index and individual builds can change. Check availability before using these pins. Use this block only on a matching setup.

~~~powershell
& $py -m pip install --index-url https://stable.repo.amd.com/rocm/whl-next/ 'torch[device-gfx1200]==2.13.0+rocm10.1.0' 'torchvision[device-gfx1200]==0.28.0+rocm10.1.0'
~~~

Our system also had integrated graphics. We used `$env:HIP_VISIBLE_DEVICES = '0'` for the discrete GPU after checking the device order. Your card may be at another index.

</details>

~~~powershell
& $py -m pip install -r studio/ComfyUI/requirements.txt
& $py -c "import torch; print(torch.__version__,torch.version.hip); print([torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])"
~~~

PyTorch exposes ROCm devices through the cuda API. Verify the actual device name. An empty list on a CUDA or ROCm machine is a reason to check your environment before downloading weights. We tested on a 16 GB Radeon with 32 GB of system RAM. Other backends and smaller cards haven't been validated here.

## 2 · Get the weights for the path you want

Run the offline checker first. It prints full local destinations and direct upstream links for each missing or mismatched file. It exits nonzero until all required files match. Review the upstream model cards, download the listed files into the matching subdirectories of ComfyUI/models, then rerun the checker.

~~~powershell
& $py studio/check_weights.py --mode both
~~~

Use `--mode multi` for Pixal3D only, or `--mode single` for TRELLIS.2 only. The [manifest](../studio/weights.json) pins filenames, byte counts and SHA-256 digests. The six weights together total 14.81 GB. Allow additional disk space for the environment, cache and generated geometry.

| Role | Model files under ComfyUI/models | Source |
|---|---|---|
| Both | `background_removal/birefnet.safetensors` | [BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet) |
| Both | `vae/trellis_2_shape_vae_bf16.safetensors` | [TRELLIS.2](https://huggingface.co/Comfy-Org/TRELLIS.2) |
| Single | `clip_vision/dino_v3_vit_l.safetensors` and `diffusion_models/trellis_2_int8_convrot.safetensors` | [TRELLIS.2](https://huggingface.co/Comfy-Org/TRELLIS.2) |
| Multi | `clip_vision/dino_v3_L_naf_fp32.safetensors` and `diffusion_models/pixal3d_multiview_int8_convrot.safetensors` | [Pixal3D](https://huggingface.co/Comfy-Org/Pixal3D) |

The two extra Pixal3D files added about 6.8 GB. No texture decoder was needed for a single-material shape. Model weights and third-party runtimes are distributed by their respective projects.

## 3 · Run the experiment

### Desktop

~~~powershell
& $py studio/studio.py
~~~

The desktop needs Tk and Blender for previews. Click **Astronaut** to load the bundled examples. Start with **Standard 512** for a trial or **Fine 1024** for comparison. Generate once in each mode with the same front image and detail level. Click **Compare**, then inspect the side and back tabs. The first paired run reuses the other mode's seed when available. Repeating an existing result chooses another seed. Use the CLI below to request the exact seed.

### Command line

Run sequentially. Either command can stand alone.

~~~powershell
$r = 'blender/References'
& $py studio/engine.py "$r/Astronaut-Front.png" --detail --seed 42
& $py studio/engine.py "$r/Astronaut-Front.png" --left "$r/Astronaut-Left.png" --back "$r/Astronaut-Back.png" --right "$r/Astronaut-Right.png" --detail --seed 42
~~~

The console prints each GLB path under `ComfyUI/output/Trellis`. A JSON sidecar records input hashes, mode, seed and resolution. To render previews for a CLI result set $glb to its path and run the following for each file.

~~~powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --python-exit-code 1 --python studio/view_sculpt.py -- $glb --preview
~~~

### What made a difference

- **Separate the views.** Feed four individual images. The fixed rig samples quarter turns at 20° field of view. For left, the visor points toward image left. Check the near arm as well as the visor.
- **Use consistent framing.** Transparent cutouts supply their own masks. For opaque images we used BiRefNet and cropped each foreground to 1024 square on black with 1.1 padding. A clipped boot changes the projected scale.
- **Inspect the surface.** The base graph uses 12 structure and 20 shape steps. Fine adds a 12-step 1024 pass. Solid remeshing at 704 in Fine or 512 in Standard with four smoothing iterations reduced surface speckling. The visor still shows some faceting. Paint and fabric color do not automatically become relief.
- **Watch memory.** We reserved 2.5 GB of VRAM and disabled pinned memory and caching. If initialization fails check `studio/ComfyUI.log`, GPU selection and the six filenames. Try Standard with other GPU-heavy apps closed.
- **Compare fairly.** Our Fine Pixal3D run took about 90 s including startup. The subsequent TRELLIS.2 run took 58 s with the service already running. These are two observations with different startup costs. Matching a seed doesn't guarantee identical meshes across hardware or software versions.

The [base JSON](../studio/shape.json) is an API graph. The Python engine wires the alternate encoder, model, crops and multi-view conditioning at runtime. For a node editor view, look for ComfyUI's native Pixal3D multi-view and TRELLIS.2 templates. They can include texture stages that this experiment skips.
