"""Brood Mother redesign, session 8: ship her.

- src/main/models/occultech_brood_mother.bbmodel: the session 7 rig (painted, glowing eyes and flames, hair cards,
  hitbox) with the bug-fix session's clips (brood_s9.py: planted-foot IK, the chase-speed walk, slam, frenzy);
- src/main/models/occultech_brood_egg.bbmodel: her egg sac (brood_egg.py).
- Refuses to ship if any two faces share a plane (they flicker in game; bosskit.checks.flicker_pairs).

Run from the repository root after the session scripts: python tools/art/bosses/brood_ship.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import rename_group  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import brood_egg as egg, brood_s3 as s3, brood_s4 as s4, brood_s9 as s9  # noqa: E402

MODELS = ROOT / "src/main/models"
MODEL_ID = "occultech_brood_mother"
RIG = s9.OUT / f"{s3.MODEL_ID}.bbmodel"


def main():
    clash = flicker_pairs(s4.rig().cubes)
    if clash:
        raise SystemExit(f"{MODEL_ID}: faces that would flicker in game: {clash[:5]}")
    rig = json.loads(RIG.read_text(encoding="utf-8"))
    rig["name"] = MODEL_ID
    clips = {c.name for c in s9.clip_set(s9.Rig())}
    rig["animations"] = [a for a in rig["animations"] if a["name"] in clips]
    # BetterModel's "h" tag turns only the head bone; "hi" (head with children) turns what hangs off it too, so the
    # eyes, jaws and anything else on the head follow where she looks
    rename_group(rig, "h_head", "hi_head")
    MODELS.mkdir(parents=True, exist_ok=True)
    (MODELS / f"{MODEL_ID}.bbmodel").write_text(json.dumps(rig, indent=1) + "\n", encoding="utf-8")
    egg_model = egg.build()
    def buried(a, b):
        """Pairs inside one bev mass: its core boxes, and edge pieces on opposite corners (their inner faces share a
        plane through the middle of the mass, which the outer pieces cover)."""
        (pa, ta), (pb, tb) = a.rsplit("_", 1), b.rsplit("_", 1)
        if pa != pb:
            return False
        if ta in "xyz" and tb in "xyz":
            return True
        return len(ta) == len(tb) == 3 and ta[:2] == tb[:2] and {ta[2], tb[2]} in ({"1", "2"}, {"0", "3"})

    clash = [c for c in flicker_pairs(egg_model.cubes) if not buried(c[1], c[3])]
    if clash:
        raise SystemExit(f"{egg.MODEL_ID}: faces that would flicker in game: {clash[:5]}")
    (MODELS / f"{egg.MODEL_ID}.bbmodel").write_bytes((egg.OUT / f"{egg.MODEL_ID}.bbmodel").read_bytes())
    print(json.dumps({"model": MODEL_ID, "animations": [a["name"] for a in rig["animations"]],
                      "elements": len(rig["elements"])}))


if __name__ == "__main__":
    main()
