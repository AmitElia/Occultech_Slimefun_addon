"""GT convertible: close-ups of the front and rear (the M8 Competition ends, redone after session 2).

Run from the repository root: python tools/art/mounts/gt_ends_views.py
Writes docs/art/mounts/gt/s2_design/ends/ and ends.png beside it.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
import gt_take3 as t  # noqa: E402
import gt_concepts as gc  # noqa: E402
from bosskit.bbmodel import Model  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s2_design/ends"


def main():
    v2.PALETTE.update(gc.PALETTE)
    m = Model("gt_ends")
    t.build(m, gc.PARK)
    f = [float(v) for v in t.P(0, 0.42, t.ZNOSE + 0.2)]
    r = [float(v) for v in t.P(0, 0.5, t.ZTAIL - 0.2)]
    shot = dict(camera="persp", player=False)
    vs = [
        dict(shot, name="front_34", mode="flat", yaw=28, height=1.0, dist=4.4, lens=35, target=f),
        dict(shot, name="front_on", mode="flat", yaw=0, height=0.75, dist=4.6, lens=45, target=f),
        dict(shot, name="front_clay", mode="clay", yaw=-32, height=1.2, dist=4.2, lens=35, target=f),
        dict(shot, name="rear_34", mode="flat", yaw=152, height=1.2, dist=4.4, lens=35, target=r),
        dict(shot, name="rear_on", mode="flat", yaw=180, height=0.8, dist=4.6, lens=45, target=r),
        dict(shot, name="rear_clay", mode="clay", yaw=-150, height=1.3, dist=4.2, lens=35, target=r),
    ]
    v2.run_blender(m.render_json(v2.PALETTE), OUT, vs)
    names = ["front_34", "front_on", "front_clay", "rear_34", "rear_on", "rear_clay"]
    sheet = Image.new("RGB", (1800, 934))
    for i, n in enumerate(names):
        sheet.paste(Image.open(OUT / f"{n}.png").resize((600, 467)), ((i % 3) * 600, (i // 3) * 467))
    sheet.save(OUT.parent / "ends.png")
    print("cubes", len(m.cubes))


if __name__ == "__main__":
    main()
