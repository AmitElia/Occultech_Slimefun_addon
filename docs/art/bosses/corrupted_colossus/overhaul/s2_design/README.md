# Corrupted Colossus, session 2: design lock

Made by `python tools/art/bosses/colossus_s2.py`, from session 1's locked take 2 (`colossus_take2.py`).
Sheets: [poses.png](poses.png) (the key poses, side and front silhouettes and clay) and [design.png](design.png) (the
bind pose, the back, the hitbox). Bone by bone: [parts.md](parts.md). Sizes: [stats.json](stats.json). Rig (flat
colours): `design/occultech_corrupted_colossus.bbmodel`.

## One model

| Model | Cubes | Bones | Size (blocks) | Hitbox |
|---|---|---|---|---|
| `occultech_corrupted_colossus` | 559 | 16 | 6.52 wide x 5.54 tall x 5.49 long | 4.0 x 5.5 x 4.6 |

**Bones (pivots inside the joints):**
- **`body`:** pivots at the hips and carries the torso and the whole open back. It tilts for the rear-up and the chest
  beat, and turns for the smash. Hanging off it:
  - `hi_head`, pivoted at the back of the neck, with `glow_eyes`;
  - `arm_<side>` at the shoulder > `forearm_<side>` at the elbow > `fist_<side>` at the wrist;
  - `piston`: the sticky piston that thrusts out of the back. It slides out along the back for the overload.
- **Legs:** `thigh_<side>` at the hip joint > `shin_<side>` at the knee > `foot_<side>` at the ankle. They hang off the
  root, not the body, so the feet stay planted while the body rears.

**Bones follow the parts:**
- The copper conduits belong to the body as far as the shoulder, then to the arm.
- The leg pipes belong to the body as far as the hip, then to the thigh.
- Each sculk patch and crack moves with the surface it grows on.

## Decisions

- **The bind pose is the knuckle stance,** which is what the model shows between clips. Every key pose is rotations of
  these bones, set down so the lowest point touches the floor.
- **Hitbox: 4 blocks wide, 4.6 long, 5.5 tall,** about 2.5 times the size of the iron golem carrier at scale 1.8.
  - It covers the body and the inner half of each arm, so a swing at a fist still lands.
  - It runs from the knuckles to the hips and up to the top of the hump. The torches and tendrils are left out.
- **Cube sizes are whole texels.** The thin redstone dust and cracks are 1 texel.

## Key poses (the fight's moments)

| Pose | In the fight |
|---|---|
| idle | the knuckle stance |
| knuckle-walk, mid-stride | moving: one arm reaching forward, the opposite leg stepping |
| rearing, fists locked overhead | the slam's 1.2 s tell |
| both fists into the ground | the slam's impact |
| a backhand haymaker | the smash (melee) |
| beating its chest, the piston thrust out | the overload below 30% |
| slumped onto its side | death |

## For later sessions

- **Session 3, draw cost:** 559 cubes is heavy.
  - Most of it is chamfered octagons: each fist alone is 64 cubes.
  - Before the in-game load test, merge the fingers' chamfers and the shell plates where the outline doesn't change.
- **Session 3, glow bones:**
  - The redstone (eyes, dust, torches, lamps, bulbs, core) needs `glow_` bones per moving part, so session 6 can tint
    it.
  - The sculk's purple spots and cracks need their own `glow_rot` bones, so the corruption can flare in the overload.
- **Session 4:** the vanilla golem face (8x10x8 at 2x) sits at exactly 2 pixels per vanilla texel.
- **Session 7:** the piston's slide becomes a position key in the overload clip.
