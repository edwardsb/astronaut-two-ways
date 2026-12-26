"""Local TRELLIS.2 and Pixal3D via ComfyUI's native nodes."""

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMFY = Path(os.environ.get("COMFYUI_ROOT", ROOT / "ComfyUI")).expanduser().resolve()
if not (COMFY / "main.py").is_file():
    raise FileNotFoundError("Point COMFYUI_ROOT at a ComfyUI checkout containing main.py")
(COMFY / "input").mkdir(exist_ok=True)
OUT = COMFY / "output" / "Trellis"
OUT.mkdir(exist_ok=True, parents=True)
LOG = ROOT / "ComfyUI.log"
VIEWS = ("front", "left", "back", "right")


def signature(paths):
    return {v: hashlib.sha256(p.read_bytes()).hexdigest() for v, p in paths.items()}


def build_graph(paths, temps, seed, detail):
    from PIL import Image, ImageOps

    multi = len(paths) > 1
    graph = json.loads((ROOT / "shape.json").read_text())
    if multi:
        graph["15"]["inputs"]["clip_name"] = "dino_v3_L_naf_fp32.safetensors"
        graph["40"]["inputs"]["unet_name"] = "pixal3d_multiview_int8_convrot.safetensors"
        graph["299"] = {
            "class_type": "Pixal3DMultiViewConditioning",
            "inputs": dict(clip_vision_model=["15", 0], fov=20.0),
        }
    crop = graph["312"]["inputs"]
    remove = False
    for i, view in enumerate(VIEWS):
        if view not in paths:
            continue
        load, mask, frame = (
            ("122", "192", "312") if i == 0 else [str(400 + 10 * i + k) for k in range(3)]
        )
        temp = COMFY / "input" / ("input_" + uuid.uuid4().hex + ".png")
        temps.append(temp)
        with Image.open(paths[view]) as im:
            img = ImageOps.exif_transpose(im).convert("RGBA")
            img.thumbnail((2500, 2500), Image.Resampling.LANCZOS)
            alpha = img.getchannel("A")
            if not alpha.getbbox():
                raise ValueError(view.title() + " image is completely transparent.")
            if alpha.getextrema()[0] < 25:
                graph[mask] = {"class_type": "InvertMask", "inputs": {"mask": [load, 1]}}
            else:
                remove = True
                graph[mask] = {
                    "class_type": "RemoveBackground",
                    "inputs": dict(bg_removal_model=["193", 0], image=[load, 0]),
                }
            img.save(temp)
        graph[load] = {"class_type": "LoadImage", "inputs": {"image": temp.name}}
        graph[frame] = {
            "class_type": "ImageCropToMask",
            "inputs": dict(crop, images=[load, 0], masks=[mask, 0]),
        }
        if multi:
            graph["299"]["inputs"][view] = [frame, 0]
    if not remove:
        del graph["193"]
    source = paths["front"]
    graph["3"]["inputs"]["seed"] = seed + 14
    graph["18"]["inputs"]["seed"] = seed
    stem = re.sub("[^a-zA-Z0-9_-]", "-", source.stem)[:48] or "Sculpt"
    graph["320"]["inputs"]["filename_prefix"] = "Trellis/" + ("Pixal3D-" if multi else "") + stem
    if detail:
        graph["241"]["inputs"]["resolution"] = 704
        graph["94"] = {
            "class_type": "Trellis2UpsampleStage",
            "inputs": dict(
                positive=["91", 0],
                negative=["91", 1],
                shape_latent=["18", 0],
                vae=["117", 0],
                target_resolution=1024,
            ),
        }
        graph["23"] = {
            "class_type": "KSampler",
            "inputs": dict(
                graph["18"]["inputs"],
                steps=12,
                scheduler="simple",
                positive=["94", 0],
                negative=["94", 1],
                latent_image=["94", 2],
            ),
        }
        graph["92"]["inputs"]["samples"] = ["23", 0]
    return graph


class Engine:
    def __init__(self):
        self.proc = None
        self.base = None
        self.job = None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def fetch(self, path, body=None, timeout=15):
        data = None if body is None else json.dumps(body).encode()
        r = urllib.request.Request(
            self.base + "/api" + path, data, {"Content-Type": "application/json"}
        )
        try:
            with self.opener.open(r, timeout=timeout) as f:
                return (
                    json.load(f)
                    if f.status != 204
                    and f.headers.get("Content-Type", "").startswith("application/json")
                    else None
                )
        except urllib.error.HTTPError as e:
            raise RuntimeError(e.read().decode(errors="replace")[:1800]) from e

    def start(self, report=print):
        if self.proc and self.proc.poll() is None:
            return
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.base = "http://127.0.0.1:" + str(port)
        env = dict(
            os.environ,
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            HF_HUB_DISABLE_TELEMETRY="1",
            PYTHONUTF8="1",
            HF_HOME=str(ROOT / "cache" / "hf"),
            TORCH_HOME=str(ROOT / "cache" / "torch"),
            PYTHONNOUSERSITE="1",
        )
        opts = [
            "--offline",
            "--listen",
            "127.0.0.1",
            "--port",
            str(port),
            "--disable-auto-launch",
            "--disable-all-custom-nodes",
            "--disable-metadata",
            "--reserve-vram",
            "2.5",
            "--disable-pinned-memory",
            "--cache-none",
            "--use-pytorch-cross-attention",
        ]
        with LOG.open("w", encoding="utf8") as f:
            self.proc = subprocess.Popen(
                [sys.executable, "-u", "main.py", *opts],
                env=env,
                cwd=COMFY,
                stdout=f,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        report("Starting ComfyUI locally")
        for i in range(210):
            if self.proc.poll() is not None:
                raise RuntimeError(
                    "ComfyUI stopped during startup. See ComfyUI.log.\n"
                    + LOG.read_text(errors="replace")[-650:]
                )
            try:
                sysinfo = self.fetch("/system_stats", timeout=3)
            except (OSError, ValueError):
                time.sleep(1)
                continue
            name = sysinfo["devices"][0]["name"]
            report(name + " ready")
            return
        self.stop()
        raise RuntimeError("ComfyUI startup timed out. See ComfyUI.log.")

    def run(self, source, report=print, seed=42, detail=False):
        if isinstance(source, dict):
            if "front" not in source or len(source) < 2 or not set(source).issubset(VIEWS):
                raise ValueError("Choose a front view and at least one other view.")
            paths = {v: Path(p) for v, p in source.items()}
        else:
            paths = {"front": Path(source)}
        ids = signature(paths)
        if len(set(ids.values())) != len(ids):
            raise ValueError("A reference was used twice. Use distinct views.")
        temps = []
        try:
            graph = build_graph(paths, temps, seed, detail)
            self.start(report)
            queued = self.fetch("/prompt", {"prompt": graph}, timeout=70)
            self.job = queued["prompt_id"]
            report("Preparing models")
            prev = ""
            while True:
                time.sleep(1.5)
                if self.proc.poll() is not None:
                    raise RuntimeError("ComfyUI exited. See ComfyUI.log.")
                result = self.fetch("/history/" + self.job, timeout=120).get(self.job)
                if result:
                    break
                try:
                    with LOG.open("rb") as f:
                        f.seek(max(0, LOG.stat().st_size - 12500))
                        recent = f.read().decode("utf8", "ignore").split("got prompt")[-1]
                    txt = "Processing the reference"
                    if "Requested to load BiRefNet" in recent:
                        txt = "Removing the background"
                    if "Requested to load Dino" in recent:
                        txt = "Reading the reference"
                    if "Requested to load Trellis2" in recent:
                        txt = "Loading Pixal3D" if len(paths) > 1 else "Loading TRELLIS.2"
                    steps = re.findall(r"\|\s*(\d+)/(12|20) \[", recent)
                    if steps:
                        n, last = steps[-1]
                        second = any(x == "20" for _, x in steps)
                        txt = (
                            "Sculpting the surface"
                            if last == "20"
                            else "Refining the surface"
                            if second
                            else "Building the structure"
                        )
                        txt += f"    {n} / {last}"
                        if last == n and second:
                            txt = "Decoding the 3D mesh"
                    if "Remesh DC:" in recent:
                        txt = "Cleaning up the surface"
                    if txt != prev:
                        report(txt)
                        prev = txt
                except OSError:
                    pass
            if result["status"]["status_str"] != "success":
                for typ, info in result["status"]["messages"]:
                    if typ == "execution_error":
                        raise RuntimeError(
                            info["node_type"] + " / " + info["exception_message"][:800]
                        )
                raise RuntimeError("Generation stopped.")
            outputs = result["outputs"]["320"]
            for items in outputs.values():
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("filename", "").endswith(".glb"):
                            dest = OUT / Path(item["filename"]).name
                            if dest.is_file():
                                info = dict(
                                    mode="Pixal3D" if len(paths) > 1 else "TRELLIS.2",
                                    references=ids,
                                    resolution=1024 if detail else 512,
                                    seed=seed,
                                )
                                dest.with_suffix(".json").write_text(
                                    json.dumps(info, indent=2), encoding="utf8"
                                )
                                return dest
            raise RuntimeError("Check the Trellis output folder. No GLB reported.")
        finally:
            self.job = None
            for temp in temps:
                temp.unlink(missing_ok=True)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=20)


if __name__ == "__main__":
    e = Engine()
    try:
        import argparse

        parser = argparse.ArgumentParser()
        parser.add_argument("front", type=Path)
        for v in VIEWS[1:]:
            parser.add_argument("--" + v, type=Path)
        parser.add_argument("--detail", action="store_true")
        parser.add_argument("--seed", type=int, default=42)
        args = parser.parse_args()
        paths = {v: getattr(args, v) for v in VIEWS if getattr(args, v)}
        print(e.run(paths if len(paths) > 1 else args.front, seed=args.seed, detail=args.detail))
    finally:
        e.stop()
