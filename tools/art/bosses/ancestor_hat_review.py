"""Gallus, the Ancestor: the eggshell hat's review after session 7 (revision r1).

Close-ups of the hat (front, side, back, from about 10 blocks, and the cracked twin), rendered the way the game shades
a model (ancestor_gameview: unlit, each face darkened by its direction), not under the Blender review lights, which
aim at the floor and light a part 9 blocks up from below.

Run from tools/art after ancestor_s6.py: python bosses/ancestor_hat_review.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s5 as a5  # noqa: E402
from bosses import ancestor_s2 as s2, ancestor_s4 as s4, ancestor_s6 as s6  # noqa: E402
from bosses.ancestor_gameview import render_game  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/r1_hat"


def main():
    m, _, _ = s6.rig()
    bb = json.loads((s6.OUT / f"{s6.NAME}.bbmodel").read_text(encoding="utf-8"))
    atlas = s6.OUT / f"{s6.NAME}.png"
    hc = s4.to_blender(next(c for c in m.cubes if c.group.name == "hi_head" and c.name == "head").corners().mean(0))
    at = (hc[0], hc[1], hc[2] + 0.9)
    vs = [{"name": "front", "location": (hc[0] + 1.5, hc[1] + 5.5, hc[2] + 2.2), "target": at, "scale": 4.2},
          {"name": "side", "location": (hc[0] + 6, hc[1] + 0.5, hc[2] + 1.8), "target": at, "scale": 4.2},
          {"name": "back", "location": (hc[0] - 3, hc[1] - 4, hc[2] + 3), "target": at, "scale": 4.2},
          {"name": "far", "location": (13, 15, 10), "target": (0, -0.6, 5.0), "scale": 16.5}]
    vs = [dict(v, player=v["name"] == "far") for v in vs]
    s2.reset(m)
    render_game(m, bb, atlas, OUT / "hat", vs)
    B = s2.bones_of(m)
    B["hat_whole"].shown, B["hat_cracked"].shown = False, True
    render_game(m, bb, atlas, OUT / "hat", [dict(vs[0], name="cracked_front"), dict(vs[1], name="cracked_side")])
    names = ["front", "side", "back", "far", "cracked_front", "cracked_side"]
    labels = ["front", "side", "back", "about 10 blocks", "cracked (first warning hit), front", "cracked, side"]
    a5.grid([OUT / "hat" / f"{n}.png" for n in names], labels, OUT / "hat_sheet.png",
            "The eggshell hat, revised (game shading)", cols=3, tw=470, th=352)


if __name__ == "__main__":
    main()
