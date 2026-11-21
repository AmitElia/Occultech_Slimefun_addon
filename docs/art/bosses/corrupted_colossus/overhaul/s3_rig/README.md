# Corrupted Colossus, session 3: rig and pose test

Made by `python tools/art/bosses/colossus_s3.py`, on top of the session 2 design lock (`colossus_s2.py`).
Sheet: [poses.png](poses.png) shows every key pose on the finished rig, in clay and in the flat colours BetterModel draws.
Numbers: [report.json](report.json). Pivots: [pivots.md](pivots.md).
Review model (never shipped): `occultech_corrupted_colossus_rig.bbmodel`, copied into `run/` and `run-mythic-b/`.

## Draw cost: 169 displays down to 100

BetterModel draws each bone as one item display, plus one more for every cube angle it can't keep inside the bone's
item model. Single turns of 22.5 or 45 degrees are free; anything else costs one display per distinct angle. Session
2's rig cost 169 displays, 77 of them in the body. These changes brought it down, with the look unchanged in every
render:

- **The rest spine at exactly 45 degrees** (it was 35). The whole torso and the back's machine now share free angles.
  The hips are 3 units lower, so the height stays at 5.6 blocks. The gorilla stands slightly more upright.
- **The shell plates** run along the hole's straight sides and its hip end. Each plate is bent outward by 22.5 or 45
  degrees, alternating, at different heights and lengths, so the rim still reads as torn.
- **Torches stand upright** and the tendrils stick straight out of their patch. The cracks zigzag at +-22.5 degrees.
- **The fists:** the back of the hand, the knuckles and the thumb are angled at 22.5 degrees.
- **The face is level** in the bind pose.
- **Removed:** the lever, which was at an odd angle.

| | Session 2 | Session 3 |
|---|---|---|
| Cubes | 559 | 548 |
| Displays | 169 | 100, including 9 new glow bones |

For comparison: Heartwood Horror 93, Archevoker 95, the Dread Vanguard pair 176.

## Bones

| Bone | Parent | Notes |
|---|---|---|
| `colossus` | root | The pose's floor offset goes here. |
| `body` | colossus | Pivots at the hips. |
| `hi_head` > `glow_eyes` | body | |
| `arm_<side>` > `forearm_<side>` > `fist_<side>` | body | The shoulder, the elbow, the wrist. |
| `piston` | body | Slides out of the back. |
| `thigh_<side>` > `shin_<side>` > `foot_<side>` | colossus | |

**Glow bones** sit at their parent's pivot and never turn on their own:

| Glow bone | What it holds |
|---|---|
| `glow_circuit` | The back's machine, the core, the lamps, the chest lamp. |
| `glow_rot` | The body's sculk spots and cracks. Session 6 can make the corruption flare in the overload. |
| `glow_eyes` | The eyes, the cheek veins, the head's crack and its sculk spots. |
| `glow_arm_<side>`, `glow_fore_<side>`, `glow_thigh_<side>` | The dust, the bulbs and the bracer torches on the limbs. |

## Checks

- **Flicker:** no faces share a plane. The resolver nudged 194 cubes by a fraction of a texel.
- **Pivots:** every moving bone's pivot is inside its joint. The check also lists the glow bones, which is expected:
  they sit at their parent's joint, away from their own cubes.
- **Tags:** only `hi_head`, the `glow_` bones and `ob_hitbox` carry BetterModel tags.
- **Long cubes:** the 52-unit shoulder yoke is split in two, because an item model stops at 48. The longest cube is now
  44 units.
- **Hitbox:** 4.0 x 5.6 x 4.6 blocks.
- **In BetterModel:** test server b built the rig with no errors: 143 files, an item model for every bone.
- **Animations:** the seven key poses, for `/bm test occultech_corrupted_colossus_rig <pose>`:
  `idle`, `walk`, `rear`, `slam`, `smash`, `overload`, `death`.
  - Each pose has a position key on `colossus` that sets it on the floor.
  - The overload also slides `piston` 10 units out of the back.

## Not yet checked

- **In a real client:** nobody has looked at it in a real client yet.
- **Glow bones:** the flat colours are full-bright on the glow bones only.
