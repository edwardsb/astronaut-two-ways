"""Offline weight verification. Prints each missing file's upstream URL."""

import argparse
import hashlib
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--mode", choices=["single", "multi", "both"], default="both")
opts = p.parse_args()
models = Path(os.environ.get("COMFYUI_ROOT", root / "ComfyUI")).expanduser().resolve() / "models"
errors = 0
for name, meta in json.loads((root / "weights.json").read_text()).items():
    if opts.mode == "single" and meta["repo"].endswith("Pixal3D"):
        continue
    if opts.mode == "multi" and meta["repo"].endswith("TRELLIS.2") and not name.startswith("vae/"):
        continue
    file = models / name
    ok = False
    if file.is_file() and file.stat().st_size == meta["bytes"]:
        with file.open("rb") as f:
            ok = hashlib.file_digest(f, "sha256").hexdigest() == meta["sha256"]
    if ok:
        print("OK", name)
    else:
        print("Missing or checksum mismatch:", file)
        print("https://huggingface.co/" + meta["repo"] + "/resolve/main/" + name)
        errors += 1
raise SystemExit(int(errors > 0))
