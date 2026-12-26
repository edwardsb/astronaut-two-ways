"""Desktop launcher for the native ComfyUI TRELLIS.2 and Pixal3D pipelines."""

import ctypes
import json
import os
import queue
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from engine import OUT, ROOT, VIEWS, Engine, signature
from PIL import Image, ImageOps, ImageTk

BLENDER = os.environ.get("BLENDER_BIN", "blender")


def open_models():
    if sys.platform == "win32":
        os.startfile(OUT)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(OUT)])


def open_blender(path, preview=False):
    cmd = [str(BLENDER), "--factory-startup", "--disable-autoexec"]
    if preview:
        cmd += ["--background", "-t", "6", "--python-exit-code", "1"]
    cmd += ["--python", str(ROOT / "view_sculpt.py"), "--", str(path)]
    if preview:
        with (ROOT / "Blender-preview.log").open("w", encoding="utf8") as log:
            subprocess.run(
                cmd + ["--preview"],
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
                timeout=240,
            )
    else:
        subprocess.Popen(cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), cwd=ROOT)


def previewfile(p, side):
    return p.with_name(p.stem + side + ".png")


BG = "#101923"
CARD = "#1a2735"
MUTED = "#adbfce"
TEXT = "#f3f7fa"
TEAL = "#7ae1c9"
ALT = "#293d50"


def label(frame, text, size=11, col=TEXT, bold=False, **kw):
    return tk.Label(
        frame,
        text=text,
        bg=frame["bg"],
        fg=col,
        font=("Segoe UI", size, "bold" if bold else "normal"),
        anchor="w",
        **kw,
    )


def button(frame, text, action, primary=False):
    return tk.Button(
        frame,
        text=text,
        command=action,
        bd=0,
        relief="flat",
        bg=TEAL if primary else ALT,
        fg=BG if primary else TEXT,
        activebackground="#95e9d6" if primary else "#3e5367",
        activeforeground=BG if primary else TEXT,
        disabledforeground="#7890a6",
        font=("Segoe UI", 11, "bold"),
        pady=5,
        padx=13,
        cursor="hand2",
    )


class Studio:
    def __init__(self, win):
        self.w = win
        win.tk.call("tk", "scaling", 1.333333)
        win.title("TRELLIS.2  +  Pixal3D    /    Local 3D Studio")
        win.configure(bg=BG)

        win.minsize(860, 660)
        win.geometry("1060x740")
        self.engine = Engine()
        self.q = queue.Queue()
        self.busy = False
        self.last = None
        self.multi = tk.BooleanVar(value="--pixal" in sys.argv)
        self.compare = tk.BooleanVar(value="--compare" in sys.argv)
        self.hd = tk.BooleanVar(value=True)
        self.state = tk.StringVar(value="Ready")
        self.refs = {}
        self.result = {}
        self.view = "Image"
        self.task = None
        self.controls = []
        header = tk.Frame(win, bg=BG)
        header.pack(fill="x", padx=22, pady=(13, 10))
        label(header, "3D Studio", 19, TEAL, True).pack(side="left", padx=(0, 24))
        for on, title in [(False, "TRELLIS.2   /   Single"), (True, "Pixal3D   /   Multi-view")]:
            self.option(header, title, self.multi, on, self.switch)
        label(header, "LOCAL  /  ComfyUI", 10, MUTED, True).pack(side="right")
        main = tk.Frame(win, bg=BG)
        main.pack(fill="both", expand=True, padx=22, pady=(0, 10))
        right = tk.Frame(main, bg=BG, width=350)
        right.pack(fill="y", side="right", padx=(18, 0))
        right.pack_propagate(False)
        left = tk.Frame(main, bg=CARD)
        left.pack(fill="both", expand=True, side="left")
        bar = tk.Frame(left, bg=CARD)
        bar.pack(side="bottom", pady=12)
        self.tabs = {}
        for key, title in [
            ("Image", "Inputs"),
            ("Front", "Front"),
            ("Left", "Left"),
            ("Back", "Back"),
            ("Right", "Right"),
        ]:
            b = button(bar, title, lambda k=key: self.show(k))
            b.configure(padx=8, font=("Segoe UI", 10, "bold"))
            b.pack(side="left", padx=2)
            self.tabs[key] = b
        self.dual = button(bar, "Compare", self.toggle)
        self.dual.configure(padx=8, font=("Segoe UI", 10, "bold"))
        self.dual.pack(side="left", padx=(7, 0))
        self.preview = tk.Canvas(left, bg=CARD, highlightthickness=0)
        self.preview.pack(expand=True, fill="both", padx=5, pady=(6, 0))
        self.preview.bind("<Configure>", self.resize)
        self.preview.bind("<Button-1>", self.clicked)
        top = tk.Frame(right, bg=BG)
        top.pack(fill="x", pady=(0, 5))
        self.heading = label(top, "01    REFERENCES", 10, MUTED, True)
        self.heading.pack(side="left")
        for title, fn in [("Astronaut", self.example), ("Clear", self.clear)]:
            a = button(top, title, fn)
            a.configure(font=("Segoe UI", 10), pady=2, padx=7)
            a.pack(side="right", padx=(6, 0))
            self.controls.append(a)
        self.panel = tk.Frame(right, bg=BG)
        self.panel.pack(fill="x")
        self.slots = {}
        for i, v in enumerate(VIEWS):
            row = tk.Frame(self.panel, bg=BG)
            row.grid(row=i, column=0, sticky="ew", pady=2)
            self.panel.columnconfigure(0, weight=1)
            lbl = label(row, v.title(), 11, TEXT, True, width=7)
            lbl.pack(side="left")
            x = button(row, "×", lambda k=v: self.remove(k))
            x.configure(pady=1, padx=9)
            x.pack(side="right", padx=(4, 0))
            b = button(row, "Choose…", lambda k=v: self.browse(k))
            b.configure(pady=1, padx=8, font=("Segoe UI", 10), anchor="w", width=23)
            b.pack(side="left", expand=True, fill="x")
            self.slots[v] = (row, b, x)
            self.controls.extend([b, x])
        self.hint = label(right, "", 10, MUTED, justify="left", wraplength=349)
        self.hint.pack(fill="x", pady=(4, 8))
        label(right, "02    SHAPE DETAIL", 10, MUTED, True).pack(fill="x")
        row = tk.Frame(right, bg=BG)
        row.pack(fill="x", pady=(4, 7))
        for title, on in [("Standard   512", False), ("Fine   1024", True)]:
            self.option(row, title, self.hd, on, self.switch, True)
        self.go = button(right, "Generate 3D model", self.generate, True)
        self.go.pack(fill="x", pady=(0, 8))
        self.progress = ttk.Progressbar(right, mode="indeterminate")
        self.progress.pack(fill="x")
        label(
            right, "", 10, TEAL, False, textvariable=self.state, wraplength=345, justify="left"
        ).pack(fill="x", pady=(3, 6))
        label(right, "03    RESULT", 10, MUTED, True).pack(fill="x")
        self.gname = label(right, "", 10)
        self.gname.pack(fill="x", pady=(2, 5))
        self.launch = button(right, "Open in Blender", self.blender)
        self.launch.pack(fill="x")
        line = tk.Frame(right, bg=BG)
        line.pack(fill="x", pady=6)
        button(line, "Models folder", open_models).pack(
            side="left", fill="x", expand=True, padx=(0, 3)
        )
        self.advanced = button(line, "ComfyUI", self.comfy)
        self.advanced.pack(side="left", fill="x", expand=True, padx=(3, 0))
        self.note = label(
            right,
            "GLB sculpt  /  Check scale and geometry before printing.",
            9,
            MUTED,
            wraplength=343,
            justify="left",
        )
        self.note.pack(fill="x")
        if (
            len(sys.argv) > 1
            and Path(sys.argv[1]).is_file()
            and Path(sys.argv[1]).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp")
        ):
            self.assign("front", Path(sys.argv[1]))
        else:
            self.example()
        self.w.protocol("WM_DELETE_WINDOW", self.close)
        win.after(180, self.tick)

    def option(self, row, title, var, val, fn, expand=False):
        b = tk.Radiobutton(
            row,
            text=title,
            value=val,
            indicatoron=0,
            variable=var,
            command=fn,
            selectcolor="#196054",
            bg=ALT,
            fg=TEXT,
            activebackground="#237568",
            activeforeground=TEXT,
            font=("Segoe UI", 11, "bold"),
            padx=12,
            pady=7,
            borderwidth=0,
            cursor="hand2",
        )
        b.pack(side="left", expand=expand, fill="x", padx=2)
        self.controls.append(b)

    def example(self):
        self.refs = {
            v: ROOT.parent / "blender" / "References" / ("Astronaut-" + v.title() + ".png")
            for v in VIEWS
        }
        self.refs = {k: p for k, p in self.refs.items() if p.exists()}
        self.sample = True
        self.switch()

    def clear(self):
        self.refs = {}
        self.sample = False
        self.switch()

    def remove(self, k):
        self.refs.pop(k, None)
        self.switch(inputs=True)

    def assign(self, v, p):
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception:
            messagebox.showerror("Image unavailable", "Choose a valid PNG, JPEG or WebP image.")
            return
        if getattr(self, "sample", False) and self.refs.get(v) != p:
            self.refs.clear()
        self.sample = False
        self.refs[v] = p
        self.switch(inputs=True)

    def browse(self, v):
        if self.busy:
            return
        p = filedialog.askopenfilename(
            title="Choose " + v + " view", filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")]
        )
        if p:
            self.assign(v, Path(p))

    def switch(self, inputs=False):
        multi = self.multi.get()
        self.heading.configure(text="01    REFERENCES" if multi else "01    REFERENCE")
        self.hint.configure(
            text=(
                "Front + 1–3 other views. In the left view the subject faces left. Match poses across images."
                if multi
                else "Choose one clear, full view of your subject."
            )
        )
        for v, (row, b, x) in self.slots.items():
            if multi or v == "front":
                row.grid()
            else:
                row.grid_remove()
            p = self.refs.get(v)
            b.configure(
                text=(p.name if len(p.name) < 30 else p.name[:20] + "…" + p.name[-8:])
                if p
                else "Choose image…",
                fg=TEXT if p else TEAL,
            )
        self.result = {}
        valid = "front" in self.refs and (not multi or len(self.refs) > 1)
        if "front" in self.refs:
            try:
                ids = signature(self.refs)
            except OSError:
                ids = {}
                valid = False
            for m in sorted(OUT.glob("*.glb"), key=lambda p: p.stat().st_mtime, reverse=True):
                try:
                    rec = json.loads(m.with_suffix(".json").read_text(encoding="utf8"))
                    mv = rec["mode"] == "Pixal3D"
                    if mv in self.result or rec["resolution"] != (1024 if self.hd.get() else 512):
                        continue
                    if rec["references"] == (ids if mv else {"front": ids["front"]}):
                        self.result[mv] = m
                except (OSError, ValueError, KeyError):
                    continue
        self.last = self.result.get(multi)
        self.ready = valid
        self.state.set(
            "Ready"
            if valid
            else "Choose a front image"
            if "front" not in self.refs
            else "Add a second angle"
        )
        self.refresh()
        if len(self.result) < 2:
            self.compare.set(False)
        if inputs:
            self.compare.set(False)
        self.show(
            "Front"
            if not inputs and self.last and previewfile(self.last, "Front").exists()
            else "Image"
        )

    def resize(self, event):
        if self.task:
            self.w.after_cancel(self.task)
        self.task = self.w.after(120, self.render)

    def clicked(self, event):
        if self.view != "Image" or self.busy:
            return
        v = (
            VIEWS[
                2 * int(event.y >= self.preview.winfo_height() / 2)
                + int(event.x >= self.preview.winfo_width() / 2)
            ]
            if self.multi.get()
            else "front"
        )
        self.browse(v)

    def render(self):
        self.task = None
        c = self.preview
        c.delete("all")
        self.photos = []
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return

        def tile(p, title, x, y, width, height):
            cx = x + width / 2
            c.create_text(cx, y + 16, text=title, fill=TEAL, font=("Segoe UI", 11, "bold"))
            cy = y + height / 2 + 14
            if not p or not p.exists():
                c.create_text(
                    cx,
                    cy,
                    text="+   Choose image" if self.view == "Image" else "Preview unavailable",
                    fill=MUTED,
                    font=("Segoe UI", 11),
                )
                return
            try:
                with Image.open(p) as im:
                    a = ImageOps.exif_transpose(im).convert("RGBA")
                    a.thumbnail(
                        (max(10, int(width) - 10), max(10, int(height) - 38)),
                        Image.Resampling.LANCZOS,
                    )
                    photo = ImageTk.PhotoImage(a)
                    self.photos.append(photo)
                    c.create_image(cx, cy, image=photo)
            except OSError:
                c.create_text(cx, cy, text="Image unavailable", fill=MUTED)

        multi = self.multi.get()
        if self.view == "Image":
            if multi:
                for i, v in enumerate(VIEWS):
                    tile(self.refs.get(v), v.title(), i % 2 * w / 2, i // 2 * h / 2, w / 2, h / 2)
            else:
                tile(self.refs.get("front"), "Reference", 0, 0, w, h)
        else:
            pair = self.compare.get() and len(self.result) == 2
            for i, m in enumerate((False, True) if pair else (multi,)):
                width = w / 2 if pair else w
                title = (
                    ("Pixal3D   ·   " + str(len(self.refs)) + " views")
                    if m
                    else "TRELLIS.2   ·   Front input"
                )
                tile(previewfile(self.result[m], self.view), title, i * width, 0, width, h)

    def toggle(self):
        self.compare.set(not self.compare.get())
        self.show("Front" if self.view == "Image" else self.view)

    def show(self, k):
        self.view = k
        if k == "Image":
            self.compare.set(False)
        self.preview.configure(cursor="hand2" if k == "Image" else "")
        for name, b in self.tabs.items():
            b.configure(
                bg="#186153" if name == k else ALT,
                state="normal"
                if name == "Image" or (self.last and previewfile(self.last, name).exists())
                else "disabled",
            )
        self.dual.configure(
            bg="#186153" if self.compare.get() else ALT,
            state="normal" if len(self.result) == 2 else "disabled",
        )
        self.render()

    def refresh(self):
        self.gname.configure(
            text=self.last.name[:44] if self.last else "New models save automatically."
        )
        self.launch.configure(
            state="normal" if self.last and not self.busy else "disabled",
            text="Open " + ("Pixal3D" if self.multi.get() else "TRELLIS.2") + " in Blender",
        )
        self.go.configure(state="normal" if self.ready and not self.busy else "disabled")

    def blender(self):
        if self.last:
            try:
                open_blender(self.last)
            except Exception as exc:
                messagebox.showerror("Blender", str(exc))

    def lock(self, b):
        self.busy = b
        for btn in [self.go, self.advanced, *self.controls]:
            btn.configure(state="disabled" if b else "normal")
        if b:
            self.progress.start(16)
            self.start = time.monotonic()
        else:
            self.progress.stop()
        self.refresh()

    def generate(self):
        self.start_work(False)

    def comfy(self):
        self.start_work(True)

    def start_work(self, advanced):
        if self.busy:
            return
        detail = self.hd.get()
        source = self.refs.copy() if self.multi.get() else self.refs.get("front")
        # Pair the first result in either mode with the existing result in the other.
        other = self.result.get(not self.multi.get())
        seed = random.randint(1, 2**31 - 1)
        if not self.last and other:
            try:
                seed = int(
                    json.loads(other.with_suffix(".json").read_text(encoding="utf8"))["seed"]
                )
            except (OSError, ValueError, KeyError):
                pass
        self.message = "Starting locally"
        self.lock(True)

        def worker():
            report = lambda s: self.q.put(("status", s))
            try:
                if advanced:
                    self.engine.start(report)
                    webbrowser.open(self.engine.base)
                    self.q.put(("advanced", "ComfyUI open  •  Keep this window open"))
                    return
                model = self.engine.run(source, report, seed, detail)
                report("Rendering the four angles")
                try:
                    open_blender(model, True)
                except Exception:
                    traceback.print_exc()
                self.q.put(("done", model))
            except Exception as ex:
                traceback.print_exc()
                self.q.put(("error", str(ex)))

        threading.Thread(target=worker, daemon=True).start()

    def tick(self):
        while not self.q.empty():
            what, data = self.q.get()
            if what == "status":
                self.message = data
                continue
            self.lock(False)
            if what == "done":
                self.last = data
                self.result[self.multi.get()] = data
                self.refresh()
                self.show("Front" if previewfile(data, "Front").exists() else "Image")
                self.state.set(
                    "Saved locally  •  " + str(round(time.monotonic() - self.start)) + " s"
                    if previewfile(data, "Front").exists()
                    else "GLB saved. Check BLENDER_BIN for previews."
                )
            elif what == "error":
                self.state.set("Generation stopped. See ComfyUI.log.")
                messagebox.showerror(
                    "3D Studio", data[:550] + "\n\nTry Standard mode after closing GPU-heavy apps."
                )
            else:
                self.state.set(data)
        if self.busy:
            self.state.set(self.message + "   ·   " + str(int(time.monotonic() - self.start)) + "s")
        self.w.after(350, self.tick)

    def close(self):
        if self.busy and not messagebox.askyesno(
            "Close 3D Studio?", "Stop this generation and close the local engine?"
        ):
            return
        self.engine.stop()
        self.w.destroy()


if __name__ == "__main__":
    log = (ROOT / "Launcher.log").open("a", encoding="utf8", buffering=1)
    sys.stderr = sys.stdout = log
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()
    win = tk.Tk()
    app = Studio(win)
    if "--smoke-test" in sys.argv:

        def check():
            print(
                "Studio ready",
                app.w.winfo_geometry(),
                app.preview.winfo_width(),
                app.preview.winfo_height(),
                app.last,
                app.view,
                app.hd.get(),
                app.launch["state"],
                app.advanced.winfo_y(),
                app.advanced.winfo_height(),
            )
            win.destroy()

        win.after(900, check)
    try:
        win.mainloop()
    finally:
        app.engine.stop()
