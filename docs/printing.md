# Getting a miniature onto two flat feet

[Walkthrough](../README.md) · [Blender build](blender.md) · [Local inference](studio.md)

## The boot problem

We expected the generated mesh to need a major repair. In fact the Fine GLB already had one closed shell. Remeshing the whole thing again risked erasing the tiny suit folds. After scaling it to 100 mm we measured the bottom of each boot in narrow strips along Y. The rear sole rose by about a millimeter along its length.

We lowered the measured strips locally, blended that correction out within the bottom 6 mm and cut and capped both soles at Z=0. An early cut trapped a 0.05 mm tall pocket. It had closed edges and still failed our **one-shell** test. Adjusting the front boot's profile produced two clean footprints. Together they cover about 277 mm². The solid model's projected center of volume sits inside their support polygon. Infill and wall settings can change the physical balance.

### Repeat the cleanup

Download [the original four-view GLB](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-Fine.glb) into `downloads`. Use this exact asset for the measured sole offsets. Never reuse those coordinates on a different seed, stance or scale without measuring again.

~~~powershell
$blender = 'blender'
$bg = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
$scripts = 'skills/local-figure-print/scripts'
& $blender @bg --python "$scripts/prepare.py" -- downloads/Pixal3D-Fine.glb build/pixal --height 100 --sole-profile blender/pixal3d-soles-100mm.json
& $blender @bg --python "$scripts/audit.py" -- 100 build/pixal.stl
~~~

Use a fresh output stem. The blend retains the original shape in a hidden object. To audit a release STL directly, replace `build/pixal.stl` with its path. Look for one island, positive volume, paired edges, zero detected crossings and a passing reimport. Check each contact area separately. Small changes in cap triangulation can change the face count by a few triangles. The released Pixal3D file has 1,647,392 faces.

## What we sliced

We reopened each project in Bambu Studio 02.09.02.65 and sliced locally. No repairs or slice warnings were reported. These are estimates from the resulting toolpaths, including setup and supports. No physical print has been verified.

| Project | Layer | Total time | Total PLA | Support paths, approx. |
|---|---:|---:|---:|---:|
| [Hand-built](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Hand-built-P2S-0.12mm.3mf) | 0.12 mm | 2 h 49 min | 29.06 g | 4.6 g |
| [Pixal3D, faster](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-P2S-0.12mm.3mf) | 0.12 mm | 2 h 43 min | 25.65 g | 4.9 g |
| [Pixal3D, fine](https://github.com/edwardsb/astronaut-two-ways/releases/download/v1.0.0/Pixal3D-P2S-0.08mm.3mf) | 0.08 mm | 3 h 55 min | 25.93 g | 4.4 g |

**For the first try** I'd keep the size and use 0.12 mm. If the curved helmet is the priority, try 0.08 mm. Halving the height also halves the width of every finger groove, buckle and strap. A smaller layer height helps vertical stepping but doesn't restore detail narrower than the extrusion can resolve.

- Bambu Lab P2S, 0.4 mm nozzle, Bambu PLA Basic, textured PEI plate.
- High Quality preset, 0.16 mm first layer, Arachne, 3 walls, 12% gyroid, back seam.
- Outer brim 3 mm with 0.10 mm gap. Automatic slim trees from the build plate, threshold 25°.
- Three top interface layers, 0.25 mm interface spacing, 0.20 mm top gap.

Open a 3MF as a project. Review the settings against your hardware and reslice. If you're using a different machine, use an STL with your own profile. The downloadable 3MF files contain editable geometry and settings without a sliced print job.

## Where the supports go

![Pixal3D at 0.08 mm. Orange tree supports reach both gloves, belt and backpack.](images/supports-08.png)

[Compare 0.12 mm trees](images/supports-12.png) · [Inspect outer paths with supports hidden](images/model-08.png)

These projections come from the sliced paths. They omit infill and inner walls. In Preview, use line type and scroll by height. For the four-view figure check both boot outlines and the brim on layer one, the forward thigh near 33 mm, the low glove at 41–43 mm, belt at 51–53 mm and raised fist and elbow at 55–59 mm. The broad backpack contacts sit around 62–66 mm. A branch runs into the raised armpit near 75 mm. On the hand-built version also check the route to the collar at 76–78 mm.

Leave the supports enabled. Expect marks under the forearm and pack. Brace the wrist and remove branches in sections. Avoid twisting the glove against the chest straps. Fasteners and shallow finger grooves may print softer than they look on screen.

### Optional local verification scripts

The supplied P2S helper was tested on Windows. Give it the full path to Bambu Studio, a fresh job folder and an audited STL. It reads installed BBL presets. Use `--profiles` for a nonstandard BBL directory. For the path projections use a Python 3.11+ environment with NumPy and Pillow 10.1+.

~~~powershell
$bambu = (Get-Command bambu-studio.exe).Source  # or set the full executable path
$scripts = 'skills/local-figure-print/scripts'
python "$scripts/p2s.py" build/pixal.stl build/p2s --layer 0.08 --angle 25 --bambu "$bambu"
python "$scripts/paths.py" build/p2s/check.3mf build/supports.png
python "$scripts/paths.py" build/p2s/check.3mf build/outer.png --part
~~~

The editable file is `project.3mf`. Keep `check.3mf` as a local slice for inspection. Check the warning string, repairs, model height and toolpaths. If measuring 3MF geometry programmatically, apply **both** component and build transforms. A part stored from −50 to +50 mm may have its 50 mm offset on either one.
