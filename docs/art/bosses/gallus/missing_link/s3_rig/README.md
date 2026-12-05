# Gallus, the Missing Link (model 2), session 3: rig and pose test

Made by `python bosses/missing_link_s3.py` (run from `tools/art`), on the [session 2](../s2_design/README.md) design.
It uses model 1's rig tools (`ancestor_s3.py`).

- **Sheet:** [poses.png](poses.png) shows the finished rig in every key pose, in clay and flat colour.
- **Rig:** `occultech_gallus_missing_link_rig.bbmodel`, a review model with one flat colour per material. It's never
  shipped.
- **Numbers:** [report.json](report.json) and [pivots.md](pivots.md).

## Draw cost: 38 displays

Session 2's geometry would have cost 79.
- **Free angles:** 184 cubes were set on the nearest free angle (a box looks the same turned by any quarter turn, so
  its sides are swapped to match). The other 23 were rounded onto a shared 22.5-degree grid. No cube moved more than
  12 degrees.
- **Per bone:** most bones cost one display. The extras are in the head (5: the crest's feathers and the bill), the
  neck (3), the Rider's seat (3), the thighs and the scarf (2 each).
- **Why it's cheaper than model 1:** the Ancestor needed 80 displays. The wings here were laid out on free angles in
  session 2, so all six wing bones cost one display each.

## Checks

- **Unique cube names:** the Rider's head box is now `rider_face`, and the flicker resolver finds cubes by name.
- **Flicker:** none. The resolver moved 59 cubes by fractions of a texel.
- **Long cubes:** the torso's 48-long masses are cut into whole-texel halves. The primaries were trimmed to 46 or less,
  so every feather stays one plane.
- **Pivots and tags:** no pivots to check and no unintended BetterModel tags. Only `hi_head` and `ob_hitbox` are tags.

## In BetterModel

Server b built the rig with no errors or warnings. To try a pose in a real client:
`/bm test occultech_gallus_missing_link_rig swoop`. Any pose name works: glide, flap_up, flap_down, bank, bomb_drop,
swoop_tell, swoop, screech, crash or takeoff.
- **The floor poses:** crash and takeoff are set down by a position key on the root.
- **The thrown Rider:** in the crash, a position key on `rider` throws him clear.
- **Flight poses:** these hang from the model's origin (the feet), so they spawn at the player's feet in a test. In the
  fight, the flying entity carries them.

Nobody has seen it in a real client yet.

## For session 4 (UV)

- **The faces:** vanilla's chicken face at 5x on `head`, `bill_up`, `bill_lo` and `wattle`. The baby zombie at 3x on
  `rider_face` and the Rider's `torso`.
- **One texel per unit,** and material zones for the plumage, the flight feathers (darker toward the tips), the bony
  tail, the leather, the scarf, the goggles, the basket and the eggs.
