# Gallus, session 8a: the models and their Mythic files

Made by `python tools/art/bosses/gallus_ship.py` (run from the repository root, after the session 7 scripts). Plan:
[../plan.md](../plan.md). Numbers: [ship_report.json](ship_report.json).

Nothing about the fight changes yet: `Gallus.java` still runs the old design and doesn't spawn these. 8b starts using
them.

## What shipped

**Models** (`src/main/models/`), from the session 7 rigs as approved:

| Model | Bones | Elements | Clips | Starts hidden |
|---|---|---|---|---|
| `occultech_gallus_ancestor` | 35 | 351 | 15 | the signs, the cracked hat, `crest_bare`, the ruffles |
| `occultech_gallus_missing_link` | 37 | 221 | 13 | the signs, `rider_egg`, the ruffles |
| `occultech_gallus_broiler` | 35 | 480 | 13 | the signs, the worn hat, `laid_egg`, the ruffles |
| `occultech_gallus_last_cluck` | 28 | 201 | 12 | `golden_egg`, `last_feather`, `puff`, the ruffles |
| `occultech_gallus_chick` | 12 | 144 | 4 | `shell_hat` |
| `occultech_gallus_egg` | 8 | 216 | 6 | the hatch, golden, yolk and burst variants |
| `occultech_gallus_fossil_egg` | 4 | 45 | none | the arrival prop, split by its `shell_top` and `shell_base` bones |

The script refuses half-clear texels, any scale key below 0.3, a glow bone whose name would clash in BetterModel, a
clip list that differs from session 7's, and a skill that names a bone the model lacks. All seven passed.

**Mythic** (`src/main/mythic/`, both on `MythicPackInstaller`'s lists):
- `Mobs/Gallus.yml`: the four forms, `OCCULTECH_GALLUS_<PART>`. Each is a boss part: `fight.spawnBoss("ANCESTOR", ...)`
  wears `occultech_gallus_ancestor`.
  - **The carrier is an invisible chicken.** It draws nothing (the chicken renderer has no layers), and the model's
    `ob_hitbox` takes the hits. Silent: every sound is ours.
  - **The walk clips BetterModel plays by itself:** `walk`, `fly`, `waddle`, `run`.
  - **Health:** 175 / 150 / 115 / 60 solo, a 500 pool split 35 / 30 / 23 / 12%, the phase bands in docs/design.md.
- `Skills/Gallus.yml`: 66 skills, all generated.
  - **`GALLUS_<PART>_<CLIP>`, one per clip.** It plays the clip, shows and hides the variant bones on session 7's
    timing, and plays the E6 sounds that fall at fixed times in it (129 sound lines).
    - The signs go up as the clip starts and come down as session 7 has them.
    - The hat crumbles away at the end of `hat_off`.
    - The pecks thud at each contact.
    - The roar's tiny "bawk" comes 0.05 s before the real gust.
    - Each later form's `spawn`/`pop` carries the feather ball's burst and the new form's first call.
  - **`_LOOK_RESET`** puts every variant back as it starts. **`_LOOK_LOW`** shows the low-health ruffles for good
    (and drops the loose feathers). **`_SWALLOWED`** plays E1's swallow on the form the ball takes.
  - **Sounds tied to events** (a landing, a footfall, the hatch, the wing beats in the loop) are left to `Gallus.java`.

**`boss/tier3/GallusRig.java` (generated):** 26 entries. Each is where a part is at an effect's moment, in blocks
from the carrier's feet (ahead, up, right):
- the stomp foot; the roar's beak; the five peck contacts; the tail fan through the whip, every tick;
- the club, the throw, the hat leaving the head and where it lands;
- the egg at the bomb release; the screech; the wingtips through the dive, every tick; the crash;
- the belly flop; the slap's wing, every tick; the laid egg; the winded drop;
- the golden egg; each form's chest, where the hit feathers come off; each dazed head, where the stars circle.

## Checked

- **Unit tests:** 79 run, 0 failed.
- **On the Folia dev server (`run-folia`):** the jar installs both Mythic files and all seven models.
  - MythicMobs loads the mobs and skills with no errors, and `mm mobs info OCCULTECH_GALLUS_ANCESTOR` finds it.
  - BetterModel builds all seven, one item per drawn bone (ancestor 32, missing link 35, broiler 33, last cluck 26,
    chick 10, egg 6, fossil egg 2).
- **Old review rigs** (`*_rig`, `*_uv`, `*_hurt`, the pre-restart hen, rooster and hollow models, and the session 7 copies of the
  chick, egg and last cluck) were moved out of `run-folia`'s BetterModel folder. The installer keeps a file that
  differs from what it last installed (a staff edit), so the stale copies had blocked the new ones. `run/` and
  `run-mythic-b/` still hold their copies.

## Open

- **The fossil egg is still amber.** Its paint is session 5's. Since the r1 revision the hat is a tan hen's egg, while
  the design has the hat as half the fossil egg's shell, so they no longer match. It needs a repaint to the hat's
  tan, or a decision that the amber egg holds the hen's egg.
- **The pack** isn't published yet (8f), so nothing has been seen in a real client.
- **Flight heights:** the Missing Link's points are from the model's origin. The plugin adds its flight height (E3's
  paths).
