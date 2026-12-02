"""Christmas set: finds z-fighting in the exported item models: two faces of different elements that lie in the same
plane, face the same way and overlap. Minecraft draws both and they flicker ("overlapping textures").

python tools/art/xmas/f9_zfight.py [item ...]      (from the repository root, after f7_nexo.py)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "docs/art/furniture/christmas/f7_nexo/Nexo/pack/assets/christmas_furniture/models/item"
NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0),
           "down": (0, -1, 0)}
EPS = 0.01


def rot(axis, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def face_quad(el, face):
    lo, hi = np.array(el["from"], float), np.array(el["to"], float)
    n = np.array(NORMALS[face], float)
    a = int(np.argmax(np.abs(n)))
    coord = hi[a] if n[a] > 0 else lo[a]
    i, j = [k for k in range(3) if k != a]
    pts = []
    for u, v in ((lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])):
        p = np.zeros(3)
        p[a], p[i], p[j] = coord, u, v
        pts.append(p)
    pts = np.array(pts)
    if "rotation" in el:
        r = el["rotation"]
        m = rot(r["axis"], r["angle"])
        o = np.array(r["origin"], float)
        pts = (pts - o) @ m.T + o
        n = m @ n
    return pts, n


def clip(subject, a, b):
    """Sutherland-Hodgman: keep the part of polygon `subject` left of edge a->b (2D)."""
    out = []
    def inside(p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
    def cross(p, q):
        x1, y1, x2, y2 = a[0], a[1], b[0], b[1]
        x3, y3, x4, y4 = p[0], p[1], q[0], q[1]
        d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    for k in range(len(subject)):
        cur, prev = subject[k], subject[k - 1]
        if inside(cur):
            if not inside(prev):
                out.append(cross(prev, cur))
            out.append(cur)
        elif inside(prev):
            out.append(cross(prev, cur))
    return out


def area(poly):
    return 0.5 * abs(sum(poly[k][0] * poly[k - 1][1] - poly[k - 1][0] * poly[k][1] for k in range(len(poly))))


def ccw(poly):
    s = sum(poly[k][0] * poly[k - 1][1] - poly[k - 1][0] * poly[k][1] for k in range(len(poly)))
    return poly if s < 0 else poly[::-1]


def overlap(qa, qb, n):
    """Overlap area of two coplanar convex quads (3D points) with normal n."""
    t1 = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(n, t1)
    pa = ccw([(p @ t1, p @ t2) for p in qa])
    pb = ccw([(p @ t1, p @ t2) for p in qb])
    poly = pa
    for k in range(len(pb)):
        poly = clip(poly, pb[k - 1], pb[k])
        if not poly:
            return 0.0
    return area(poly)


def fights(model):
    faces = []
    for ei, el in enumerate(model["elements"]):
        for f in el["faces"]:
            q, n = face_quad(el, f)
            faces.append((ei, f, q, n, float(n @ q[0])))
    out = []
    for x in range(len(faces)):
        ea, fa, qa, na, da = faces[x]
        for y in range(x + 1, len(faces)):
            eb, fb, qb, nb, db = faces[y]
            if ea == eb or na @ nb < 0.999 or abs(da - db) > EPS:
                continue
            a = overlap(qa, qb, na)
            if a > 0.05:
                out.append((ea, fa, eb, fb, round(a, 2)))
    return out


def main(names):
    paths = [MODELS / f"{n}.json" for n in names] if names else sorted(MODELS.glob("*.json"))
    total = 0
    for p in paths:
        f = fights(json.loads(p.read_text(encoding="utf-8")))
        if f:
            total += len(f)
            print(f"{p.stem}: {len(f)}", f[:4])
    print("z-fighting face pairs:", total)
    return total


if __name__ == "__main__":
    main(sys.argv[1:])
