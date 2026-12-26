import pathlib
import sys

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

assert bpy.app.background and "--factory-startup" in sys.argv
f = pathlib.Path(sys.argv[-1]).resolve()
height = float(sys.argv[-2])
assert f.stat().st_size == 84 + 50 * int.from_bytes(open(f, "rb").read(84)[80:], "little")
raw = np.fromfile(f, offset=84, dtype=[("n", "<f4", 3), ("p", "<f4", (3, 3)), ("extra", "<u2")])
v, idx = np.unique(raw["p"].reshape(-1, 3), axis=0, return_inverse=True)
t = idx.reshape(-1, 3).astype("int32")
print(f, len(t), "triangles", len(v), "points", v.min(0), v.max(0), "size", np.ptp(v, axis=0))
p = v[t].astype("float64")
cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
w = np.einsum("ij,ij->i", cross, p[:, 0]) / 6
print(
    "volume",
    w.sum(),
    "center",
    (p.sum(1) * w[:, None]).sum(0) / (4 * w.sum()),
    "min area",
    np.linalg.norm(cross, axis=1).min() / 2,
)
print(
    "boot areas",
    [-cross[(p[:, :, 2] == 0).all(1) & (p[:, 0, 0] * s > 0), 2].sum() / 2 for s in [-1, 1]],
)
assert np.all(np.isfinite(v)) and abs(v[:, 2].max() - height) < 0.001 and v[:, 2].min() == 0
assert np.linalg.norm(cross, axis=1).min() > 0 and w.sum() > 0
print("flat contact mm2", -cross[(p[:, :, 2] == 0).all(1), 2].sum() / 2)
count = len(v)
u = t.ravel().astype(np.int64)
d = np.roll(t, -1, axis=1).ravel().astype(np.int64)
a = u * count + d
b = d * count + u
print(
    "edge mismatches",
    np.count_nonzero(np.sort(a) != np.sort(b)),
    "duplicates",
    len(a) - len(np.unique(a)),
)
assert np.array_equal(np.sort(a), np.sort(b)) and len(np.unique(a)) == len(a)
labels = np.arange(count)
while True:
    old = labels.copy()
    np.minimum.at(labels, u, labels[d])
    np.minimum.at(labels, d, labels[u])
    labels = labels[labels]
    if np.array_equal(old, labels):
        break
roots, sizes = np.unique(labels, return_counts=True)
print("islands", len(roots), "Euler", len(v) - len(t) // 2)
for r in np.argsort(-sizes)[:15]:
    sel = labels == roots[r]
    print("  ", sizes[r], v[sel].min(0), v[sel].max(0), "volume", w[sel[t[:, 0]]].sum())
assert len(roots) == 1
del p, cross, u, d, a, b, idx, labels, w, raw
sys.stdout.flush()
tree = BVHTree.FromPolygons(v, t, all_triangles=True)
pairs = tree.overlap(tree)
bad = [(i, j) for i, j in pairs if i < j and not set(t[i]).intersection(t[j])]
print("self overlaps", len(bad), [v[t[i]].mean(0) for i, j in bad[:5]])
del pairs, tree
sys.stdout.flush()
bpy.ops.wm.stl_import(filepath=str(f), use_scene_unit=False)
bm = bmesh.new()
bm.from_mesh(bpy.context.object.data)
print(
    "reimport",
    len(bm.faces),
    "nonmanifold vertices",
    sum(not x.is_manifold for x in bm.verts),
    "noncontinuous edges",
    sum(not e.is_contiguous for e in bm.edges),
)
assert not bad and all(x.is_manifold for x in bm.verts) and all(e.is_contiguous for e in bm.edges)
assert len(bm.faces) == len(t)
bm.free()
print("PASS")
