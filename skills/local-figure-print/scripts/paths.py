import json
import math
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

z = zipfile.ZipFile(sys.argv[1])
out = Path(sys.argv[2])
assert not out.exists()
conf = json.loads(z.read("Metadata/project_settings.config"))
assert conf["printer_model"] == "Bambu Lab P2S"
g = z.read("Metadata/plate_1.gcode").decode()
print(g[:330])
mat = list(
    map(
        float,
        re.findall(r'<item [^<>]*?transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[
            0
        ].split(),
    )
)
print("transform", mat)
xx, yy = mat[9:11]
c, s = mat[:2]
g = g[g.index("; CHANGE_LAYER") :]
typ = ""
x = y = 0
lays = defaultdict(list)
features = Counter()
weights = Counter()
fields = re.compile(r"([XYEIJ])([\d.\-]+)")
codes = {
    "Outer wall": 1,
    "Overhang wall": 2,
    "Support": 3,
    "Support transition": 4,
    "Support interface": 5,
    "Brim": 6,
    "Bridge": 7,
    "Top surface": 8,
    "Bottom surface": 9,
    "Inner wall": 10,
    "Floating vertical shell": 11,
}
records = []
for line in g.splitlines():
    if line.startswith("; FEATURE: "):
        typ = line[11:]
        continue
    if line.startswith("; Z_HEIGHT: "):
        height = float(line.split()[-1])
        continue
    if not line.startswith(("G1 ", "G2 ", "G3 ", "G0 ")) or ("X" not in line and "Y" not in line):
        continue
    pts = dict(fields.findall(line.split(";")[0]))
    a, b = x, y
    x = float(pts.get("X", x))
    y = float(pts.get("Y", y))
    if float(pts.get("E", 0)) <= 0:
        continue
    weights[typ] += float(pts["E"])
    if typ not in codes:
        continue
    code = codes[typ]
    if code == 5:
        lays[height].append(((x - xx) * c + (y - yy) * s, (y - yy) * c - (x - xx) * s))
    features[code] += 1
    if code >= 10:
        continue
    if "I" in pts or "J" in pts:
        u = a + float(pts.get("I", 0))
        v = b + float(pts.get("J", 0))
        R = math.hypot(a - u, b - v)
        th = math.atan2(b - v, a - u)
        span = math.atan2(y - v, x - u) - th
        if line[1] == "2":
            span = -((-span) % (2 * math.pi))
        else:
            span %= 2 * math.pi
        n = max(1, math.ceil(abs(span) * math.sqrt(R * 5.5)))
        for j in range(1, n):
            t = th + span * j / n
            px = u + R * math.cos(t)
            py = v + R * math.sin(t)
            records.append((a, b, px, py, height, code))
            a, b = px, py
    records.append((a, b, x, y, height, code))
print(
    "extrusion weights",
    [(k, round(v * math.pi * 0.875**2 * 0.00126, 3)) for k, v in weights.items()],
)
print("feature counts", features)
for h, loc in sorted(lays.items()):
    pp = np.array(loc)
    print(round(h, 2), len(loc), pp.min(0).round(1), pp.max(0).round(1))
D = np.array(records, dtype=np.float32)
del records
for j in [0, 2]:
    a, b = D[:, j] - xx, D[:, j + 1] - yy
    D[:, j], D[:, j + 1] = a * c + b * s, b * c - a * s
assert min(D[:, 4]) > 0
support = np.isin(D[:, 5], [3, 4, 5])
actual = D[~support & (D[:, 5] != 6)]
print("Part Z", actual[:, 4].min(), actual[:, 4].max())
print(
    "Support filament (PLA grams)",
    sum(weights[k] for k in ("Support", "Support transition", "Support interface"))
    * math.pi
    * 0.875**2
    * 0.00126,
)
print("Model path bounds", actual.min(0), actual.max(0))
cx, cy = (actual[:, 2:4].min(0) + actual[:, 2:4].max(0)) / 2
D[:, [0, 2]] -= cx
D[:, [1, 3]] -= cy
if "--part" in sys.argv:
    D = D[~support & (D[:, 5] != 6)]
scale = max(np.abs(D[:, 0:4]).max() * 2.12, D[:, 4].max() * 0.76)
step = min(10, 740 / scale, 960 / D[:, 4].max())
W = int(scale * step) + 20
H = int(D[:, 4].max() * step) + 36
margin = 30
bg = (248, 248, 245)
page = Image.new("RGB", (2 * W + margin * 3, 2 * H + margin * 3 + 190), bg)
draw = ImageDraw.Draw(page)
ink = (29, 49, 62)


def font(size):
    for fontname in [
        os.environ.get("GUIDE_FONT"),
        "DejaVuSans-Bold.ttf",
        "segoeuib.ttf",
        "Arial Bold.ttf",
    ]:
        if not fontname:
            continue
        try:
            return ImageFont.truetype(fontname, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


draw.text(
    (margin, 16),
    f"P2S    /    {conf['layer_height']} mm    /    "
    + ("Model paths" if "--part" in sys.argv else "Tree supports"),
    font=font(40),
    fill=ink,
)
for i, (title, color) in enumerate(
    [
        ("Model", (90, 144, 168)),
        ("Tree", (253, 177, 54)),
        ("Interface", (231, 68, 50)),
        ("Brim", (66, 79, 90)),
    ]
):
    if "--part" in sys.argv and i:
        continue
    bx = margin + i * min(W // 2, 225)
    draw.ellipse((bx, 94, bx + 22, 116), fill=color)
    draw.text((bx + 33, 86), title, font=font(25), fill=ink)

for name, ang in [("front", 0), ("back", np.pi), ("left", np.pi / 2), ("right", -np.pi / 2)]:
    depth = np.full((H, W), -1000, np.float32)
    code = np.zeros((H, W), np.uint8)
    for k in range(0, len(D), 60000):
        sub = D[k : k + 60000]
        a, b, q, r, z, typ = sub.T
        u = np.cos(ang)
        v = np.sin(ang)
        x0 = (a * u + b * v) * step + W / 2
        x1 = (q * u + r * v) * step + W / 2
        n = np.ceil(np.abs(x1 - x0) * 1.11).astype("int32") + 1
        ix = np.repeat(np.arange(len(n)), n)
        t = (np.arange(len(ix)) - (np.cumsum(n) - n)[ix]) / np.maximum(1, n[ix] - 1)
        x = np.rint((x0[ix] * (1 - t) + x1[ix] * t)).astype("int32")
        y = np.rint(H - 18 - z[ix] * step).astype("int32")
        dep = ((a[ix] + (q[ix] - a[ix]) * t) * v - (b[ix] + (r[ix] - b[ix]) * t) * u).astype(
            "float32"
        )
        ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        y = y[ok]
        x = x[ok]
        dep = dep[ok]
        ix = ix[ok]
        np.maximum.at(depth, (y, x), dep)
        good = dep == depth[y, x]
        code[y[good], x[good]] = typ[ix[good]]
    support = (code == 3) | (code == 4)
    h = np.where(support, 2, 1)
    orig = depth.copy()
    typ = code.copy()
    for j in range(-2, 3):
        for i in range(-2, 3):
            if i * i + j * j > 5:
                continue
            d = np.roll(orig, (j, i), axis=(0, 1))
            ok = (depth < d) & (np.roll(h, (j, i), axis=(0, 1)) >= abs(j))
            depth[ok] = d[ok]
            code[ok] = np.roll(typ, (j, i), axis=(0, 1))[ok]
    p = depth

    def shifted(y, x):
        b = np.roll(p, (y, x), axis=(0, 1))
        return np.where(b < -500, p, b)

    dx = (shifted(0, -4) - shifted(0, 4)) * step / 8
    dy = (shifted(-4, 0) - shifted(4, 0)) * step / 8
    dot = (0.76 + 0.38 * dx + 0.55 * dy) / np.sqrt(dx * dx + dy * dy + 1.0)
    val = 0.65 + 0.37 * dot
    rgb = np.array(
        [
            [248, 248, 245],
            [90, 144, 168],
            [78, 132, 156],
            [253, 177, 54],
            [249, 161, 40],
            [231, 68, 50],
            [66, 79, 90],
            [101, 153, 172],
            [103, 153, 172],
            [100, 148, 169],
        ],
        float,
    )[code]
    rgb *= (np.where(code == 0, 1.0, np.where((code >= 3) & (code <= 5), 0.99 + 0.01 * dot, val)))[
        :, :, None
    ]
    i = ["front", "back", "left", "right"].index(name)
    col = margin + (i % 2) * (W + margin)
    row = 144 + i // 2 * (H + margin + 44)
    draw.text((col + W / 2, row), name.upper(), anchor="mt", font=font(24), fill=ink)
    page.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (col, row + 34))
page.save(out)
