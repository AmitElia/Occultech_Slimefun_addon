# Gallus, the Ancestor (model 1), session 3: rig and pose test

Made by `python bosses/ancestor_s3.py` (run from `tools/art`), on top of the session 2 design lock
(`ancestor_s2.py`). Plan: [../plan.md](../plan.md).
Sheet: [poses.png](poses.png) shows every key pose on the finished rig, in clay and in the flat colours BetterModel
draws. Numbers: [report.json](report.json). Pivots: [pivots.md](pivots.md).
Review models (never shipped): `occultech_gallus_ancestor_rig.bbmodel` and `occultech_gallus_fossil_egg_rig.bbmodel`,
both copied into `run-mythic-b/`.

## Draw cost: 172 displays down to 80

BetterModel draws each bone as one item display, plus one more for every cube angle it can't keep inside the bone's
item model. A single turn of 22.5 or 45 degrees is free; any other angle costs one display per distinct angle.

| | Session 2 | Session 3 |
|---|---|---|
| Cubes | 377 | 300 (after long cubes were split) |
| Displays | 262 as built, 172 after the cheaper feet and fingers | **80** |

For comparison: Corrupted Colossus 100, Heartwood Horror 93, the Dread Vanguard pair 176.

**How it got there:**
- **Feet:** each toe is one box, splayed at exactly 22.5 degrees, with one box for each claw. This cut each foot from
  48 cubes to 8.
- **Tiny arms:** the fingers are plain boxes at 45 degrees, and the feather fan is one plane at 22.5. This cut each
  arm from 28 cubes to 15.
- **Free angles:** a box looks the same turned by any quarter turn, so every cube that sat within 12 degrees of a free
  angle was set on it, with its sides swapped to match. That covered 147 cubes.
- **Shared angles:** the other 134 cubes were rounded onto a shared 22.5-degree grid, so cubes at nearly the same
  angle now share one display. The largest change to any cube is 13 degrees, and no render shows a difference.
- **Shown in the sheet:** the shape is the same as session 2 in every pose.

## Bones

| Bone | Parent | Notes |
|---|---|---|
| `ancestor` | root | Carries each pose's floor offset. |
| `body` | ancestor | Pivots at the hips. It carries the squash and stretch as scale keys. |
| `neck` > `hi_head` > `jaw`, `hat` | body | `hat` flies off on a position key. |
| `arm_<side>` | body | The tiny arms. |
| `tail0` > `tail1` > `tail2` > `tail_fan` | body | |
| `rider` > `rider_head`, `rider_arm_left` > `rider_sign`, `rider_arm_right` | body | `rider_sign` starts hidden. |
| `thigh_<side>` > `shin_<side>` > `foot_<side>` | ancestor | |
| `shell_base`, `shell_top` | (the egg) | |

## Checks

- **Flicker:** no faces share a plane.
  - The resolver nudged 44 cubes by a fraction of a texel.
  - Each chamfered mass's narrower box is a texel shorter, so its ends don't share planes with the wider box.
  - The middle toe stands half a texel higher than the outer two.
- **Pivots:** every moving bone's pivot is inside its joint. `tail_fan` moved to the root of the sickle feathers.
- **Tags:** only `hi_head` and `ob_hitbox` carry BetterModel tags.
- **Long cubes:** an item model stops at 48 units, so every side longer than that is split (19 cubes). The longest is
  now 46.
- **Hitbox:** 4.5 x 8.5 x 6.25 blocks.
- **In BetterModel:** test server b (BetterModel 3.5.0) built both rigs with no errors or warnings: an item for every
  bone, and exactly 80 display models, the predicted number.
- **Animations:** the ten key poses, for `/bm test occultech_gallus_ancestor_rig <pose>`: `idle`, `walk`,
  `stomp_tell`, `stomp`, `roar`, `peck`, `tail_whip`, `bonk`, `hat_off`, `dazed`.
  - `stomp_tell` needs `rider_sign` shown. The fight shows it from code; `/bm test` keeps it hidden.

## Not yet checked

- **In a real client:** nobody has looked at it in a real client yet. That needs your screenshots with
  `/bm test occultech_gallus_ancestor_rig roar` on server b.
- **The head's own hit target:** it is planned for session 8, in code, as an interaction entity that follows `hi_head`.
  The model's hitbox covers only the body.
- **Session 2's sheets** still show the older feet and fingers, which were redone here.
