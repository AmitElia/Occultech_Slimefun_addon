# Gallus restart, session 3: rig and pose test

Made by `python tools/art/bosses/gallus_r3.py [--no-server]`, on top of the approved session 2 design lock
([../s2_design](../s2_design/README.md)). The look is unchanged, so session 2's sheets are still the pose previews.

## Review rigs

Six review models, here and in `run-mythic-b/plugins/BetterModel/models`. They replace the first attempt's review rigs
of the same names. None of them ship.

| Model | What it is | Clips (its key poses) |
|---|---|---|
| `occultech_gallus_hen_rig` | phase 1, hen A | `idle`, `charge`, `crow`, `guard`, `leap`, `lay`, `buck` |
| `occultech_gallus_rider_rig` | the Rider, unchanged | `stand`, `run`, `thrust`, `banner`, `point`, `knocked`, plus the hen's seven names (seated) |
| `occultech_gallus_rooster_rig` | phase 2, rooster C | `idle`, `kick`, `buffet`, `crow`, `peck`, `lay` |
| `occultech_gallus_hollow_rig` | phase 3, rotted B on rooster C | `bind`, `glide`, `dive`, `crow`, `lay`, `flap` |
| `occultech_gallus_egg_rig` | the plain egg | `idle` |
| `occultech_gallus_hollow_egg_rig` | a Hollow Egg | `idle`, `face_ash` (its face bones start hidden) |

To see a pose in game:

```
/bm test occultech_gallus_rooster_rig buffet
/bm test occultech_gallus_hen_rig crow
/bm test occultech_gallus_rider_rig crow
```

## Counts and checks

| Check | Hen | Rider | Rooster | Hollow | Egg | Hollow Egg |
|---|---|---|---|---|---|---|
| Cubes (planes among them) | 49 (18) | 28 | 260 (148) | 286 (126) | 36 | 39 |
| Displays | 12 | 10 | 48 | 47 | 1 | 4 (1 shown) |
| Faces that would flicker | 0 (8 nudges) | 0 (4) | 0 (107) | 0 (116) | 0 (31) | 0 (22) |
| Longest cube (limit 48) | 40 | 43 (the banner pole) | 36 | 36 | 10 | 16 |
| Hitbox (blocks) | 2.0 x 3.6 x 3.0 | 0.6 x 1.7 x 0.6 | 2.25 x 4.4 x 3.4 | 2.5 x 3.1 x 3.4, from 1.25 up | 0.6 x 0.75 x 0.6 | 1.0 x 1.5 x 1.0 |

- **One display per bone, confirmed by BetterModel's own build.** It wrote exactly one item model per bone: 48 for the
  rooster, 47 for the hollow, 12 for the hen. The 22.5-degree steps inside a bone cost nothing extra.
  - The fold turns a sickle's 67.5-degree segment into a 22.5-degree turn on swapped axes.
  - In phase 1 the hen and the Rider together come to 22 displays. The Dread Riders' pair is 175.
- **The feathers stay true planes in the built item models,** zero thickness with both faces kept, so they draw from
  either side (as Mojang's cold-chicken tail does).
- **Long cubes are split before the flicker pass.** The rooster's folded wing (54 units) became two pieces per cube, 12
  splits in all. Splitting after the pass had left 18 coplanar seams.
- **Planes no longer overlap themselves:** a feather's tip now starts where its body ends.
- **The many nudges are expected.**
  - The sickles' segments, the cape's feather pairs and the tail fan are planes that cross at their joints.
  - The resolver moves one of each pair a fraction of a texel. That doesn't show in the previews.
- **Cube names are unique per model** (`bone.cube`), which the resolver needs.
- **BetterModel tags as intended:**
  - `h_head`, `ob_hitbox`;
  - the hollow's `glow_core` and `glow_eyes`;
  - the Hollow Egg's three `glow_face_*`.
- **One pivot flagged:** `glow_eyes` sits at the head's pivot, away from its cubes. It never turns on its own, so this
  is as intended.

## On the server

- **BetterModel 3.5 on server b built all six with no errors.** The build was 10,405 files, and the Gallus rigs are in
  it.
- **The only warnings were MythicMobs' known `blockTypeInRadius` ones,** which have nothing to do with these models.
- The server was stopped afterwards.
- **What's left to check by eye in game:** the in-game look and the clips, using the commands above.

**Before any pack build from server b,** remove the six `_rig` files from its models folder.
