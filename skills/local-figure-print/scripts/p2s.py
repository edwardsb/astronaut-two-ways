import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

a = argparse.ArgumentParser(
    description="Build an editable P2S project and re-open it for an offline slice."
)
a.add_argument("stl", type=Path)
a.add_argument("folder", type=Path, help="New test folder")
a.add_argument("--layer", choices=["0.08", "0.12"], default="0.12")
a.add_argument("--angle", type=int, default=25)
a.add_argument("--bambu", type=Path, required=True, help="Path to the Bambu Studio executable")
a.add_argument(
    "--profiles",
    type=Path,
    help="Override directory containing BBL machine, process and filament folders",
)
args = a.parse_args()
args.bambu = args.bambu.expanduser().resolve(strict=True)
p = args.bambu.parent / "resources" / "profiles" / "BBL"
if args.profiles:
    p = args.profiles.resolve(strict=True)
dst = args.folder.resolve()
assert args.stl.is_file() and args.stl.suffix.lower() == ".stl" and 0 < args.angle < 90
dst.mkdir(parents=True, exist_ok=False)


def profile(kind, n):
    f = p / kind / (n + ".json")
    js = json.loads(f.read_text(encoding="utf-8-sig"))
    ret = profile(kind, js["inherits"]) if "inherits" in js else {}
    for u in js.get("include", []):
        ret.update(profile(kind, u))
    ret.update({k: v for k, v in js.items() if k not in ["inherits", "include"]})
    return ret


for kind, n, idkey in [
    ("machine", "Bambu Lab P2S 0.4 nozzle", "printer_settings_id"),
    ("process", args.layer + "mm High Quality @BBL P2S", "print_settings_id"),
    ("filament", "Bambu PLA Basic @BBL P2S", "filament_settings_id"),
]:
    js = profile(kind, n)
    js[idkey] = [n] if kind == "filament" else n
    if kind == "process":
        js.update(
            enable_support="1",
            support_type="tree(auto)",
            support_style="tree_slim",
            support_on_build_plate_only="1",
            initial_layer_print_height="0.16",
            support_threshold_angle=str(args.angle),
            support_interface_top_layers="3",
            support_interface_spacing="0.25",
            support_top_z_distance="0.20",
            wall_loops="3",
            sparse_infill_density="12%",
            sparse_infill_pattern="gyroid",
            wall_generator="arachne",
            brim_type="outer_only",
            brim_width="3",
            brim_object_gap="0.10",
            seam_position="back",
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower="0",
        )
    print(
        kind,
        len(js),
        {
            k: v
            for k, v in js.items()
            if k
            in [
                "nozzle_temperature",
                "layer_height",
                "printer_model",
                "name",
                "compatible_printers",
                "filament_type",
                "printable_area",
                "printable_height",
                "initial_layer_print_height",
                "initial_layer_temperature",
                "nozzle_diameter",
                "filament_id",
                "instantiation",
                "type",
            ]
        },
    )
    (dst / (kind + ".json")).write_text(json.dumps(js, indent=2), encoding="utf8")


def run(cmd):
    subprocess.run(
        [str(args.bambu), "--debug", "4", *cmd],
        cwd=dst,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=900,
    )


run(
    [
        "--load-settings",
        "machine.json;process.json",
        "--load-filaments",
        "filament.json",
        "--arrange",
        "1",
        "--orient",
        "0",
        "--curr-bed-type",
        "Textured PEI Plate",
        "--export-3mf",
        "project.3mf",
        str(args.stl.resolve()),
    ]
)
with zipfile.ZipFile(dst / "project.3mf") as z:
    assert "Metadata/plate_1.gcode" not in z.namelist()
    conf = json.loads(z.read("Metadata/project_settings.config"))
    for k in [
        "printer_model",
        "nozzle_diameter",
        "filament_settings_id",
        "layer_height",
        "curr_bed_type",
        "support_threshold_angle",
    ]:
        print(k, conf.get(k))
    assert conf["printer_model"] == "Bambu Lab P2S" and float(conf["nozzle_diameter"][0]) == 0.4
    assert abs(float(conf["layer_height"]) - float(args.layer)) < 0.001
run(["--slice", "1", "--export-3mf", "check.3mf", "project.3mf"])
r = json.loads((dst / "result.json").read_text())
plate = r["sliced_plates"][0]
print(
    "Slicer result",
    r["return_code"],
    r["error_string"],
    "warnings",
    repr(plate.get("warning_message")),
)
assert not r["return_code"]
with zipfile.ZipFile(dst / "check.3mf") as z:
    part = ET.fromstring(z.read("Metadata/model_settings.config")).find(".//mesh_stat")
    print("Mesh", part.attrib)
    assert int(part.get("face_count")) == int.from_bytes(
        open(args.stl, "rb").read(84)[80:84], "little"
    )
    assert all(int(v) == 0 for k, v in part.attrib.items() if k != "face_count")
    meta = {
        item.get("key"): item.get("value")
        for item in ET.fromstring(z.read("Metadata/slice_info.config")).findall(".//metadata")
    }
    print(meta)
    assert meta["outside"] == "false"
    head = z.open("Metadata/plate_1.gcode").read(450).decode(errors="ignore")
    print(head)
    print("Bed", z.read("Metadata/plate_1.json")[:500])
