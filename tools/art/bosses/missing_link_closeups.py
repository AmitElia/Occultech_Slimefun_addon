"""Close-ups of the Missing Link's underside, neck and wings in game shading (review renders for the r1 shape pass).
Run from tools/art: python bosses/missing_link_closeups.py <out folder> [atlas folder]"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s5 as a5
from bosses import missing_link_s4 as s4, missing_link_s5 as s5
from bosses.ancestor_gameview import render_game


def main(out, src=None):
    out = Path(out).resolve()
    src = Path(src) if src else s5.OUT
    m, _, _ = s4.rig()
    bb = json.loads((src / f"{s5.NAME}.bbmodel").read_text(encoding="utf-8"))
    atlas = src / f"{s5.NAME}.png"
    lift = 200
    z = (lift + 28) / 16
    vs = [{"name": "under", "location": (0.8, 0.4, z - 8), "target": (0, -0.4, z), "scale": 9.0},
          {"name": "under_q", "location": (-6, 7, z - 5), "target": (0, -0.2, z), "scale": 9.5},
          {"name": "neck_side", "location": (12, 1.5, z + 1), "target": (0, 2.6, z + 0.6), "scale": 6.0},
          {"name": "neck_q", "location": (7, 8, z + 3), "target": (0, 2.6, z + 0.6), "scale": 6.5},
          {"name": "wing_top", "location": (3, 0.4, z + 16), "target": (3, 0.4, z), "scale": 9.5},
          {"name": "wing_front", "location": (2, 16, z + 1.5), "target": (2, 0, z), "scale": 10.0}]
    vs = [dict(v, player=False) for v in vs]
    render_game(m, bb, atlas, out / "shots", vs, mats=s5.lifted(m, lift))
    a5.grid([out / "shots" / f"{v['name']}.png" for v in vs], [v["name"].replace("_", " ") for v in vs],
            out / "closeups.png", "The Missing Link: underside, neck, wings", cols=3, tw=470, th=352)


if __name__ == "__main__":
    main(*sys.argv[1:])
