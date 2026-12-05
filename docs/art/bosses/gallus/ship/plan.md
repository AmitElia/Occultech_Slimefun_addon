# Gallus: session 8, ship

The four models are done through session 7 and the fight effects through E6 ([../effects/plan.md](../effects/plan.md)).
Session 8 builds the plugin side. `Gallus.java` ran the old design (a joust, an unhorsed Rider, a hollowing), so this
is a rewrite of the whole fight to docs/design.md's "Gate: Gallus", not a hookup. It's split in six parts,
each shown for approval before the next.

| # | Part | Status |
|---|---|---|
| 8a | **The models and their Mythic files:** the four forms, the dino chick, the eggs and the fossil egg shipped as `occultech_gallus_*`; a skill per clip with the variant bones and E6's sounds on their timing; the generated `GallusRig` table; built on the Folia dev server. | [s8a_models](s8a_models/README.md), approved |
| 8b | **The fight's frame and the Ancestor:** one health pool over the four forms (35 / 30 / 23 / 12%), each form a boss part (`spawnBoss("ANCESTOR", ...)`), saved and resumed with its form; the arrival from the fossil egg; driven movement and gaze; the Rider's signs; seeds as the lure; stomp, roar, peck, tail whip, bonk, throw, hat crack and hat off with E2's floor warnings and impacts; `lane` and `sector` get a `hold` in FloorDecals; the first transformation (E1). | [s8b_ancestor](s8b_ancestor/README.md), approved |
| 8c | **The Missing Link:** flight paths (glide, banks, hover), the bomb run with the egg's shadow and yolk zone, the swoop, the screech, the crash after enough damage while it's low, dazed as the damage window, takeoff; E3's effects; the second transformation. | [s8c_missing_link](s8c_missing_link/README.md), approved |
| 8d | **The Broiler:** waddle and charge, belly flop and its two rings, the slap, lay_egg (splat eggs; hatch eggs moved to 8e with their chicks), winded and get_up; E4's effects; the third transformation. | [s8d_broiler](s8d_broiler/README.md), approved |
| 8e | **The Last Cluck and the eggs:** the chase (run, double back, flutter off each hit, the seeds bait and chicken-out), hatch eggs and the chick pack, splat puddles; caught, the sulk, the golden egg holding the loot and the last feather; E5's effects. | [s8e_last_cluck](s8e_last_cluck/README.md), approved |
| 8f | **Shared and release:** E6's hit feathers and low-health shed, event sounds, `Mechanic` grading (`/occultech balance`), self-test checks, the pack published, and a played fight past every mechanic's first use (the boss ship checklist). | [s8f_release](s8f_release/README.md); pack published, played fight pending |

## Rules from earlier ships (docs/art/bosses/*/overhaul/s8_ship)

- The carrier draws nothing when invisible: Gallus rides invisible chickens (the 26.2 chicken renderer has no layers).
- Movement and gaze are driven in code every tick; the model's `hi_head` follows the carrier's head.
- Effects leave the model's real parts: `GallusRig` holds their positions at each effect's moment.
- No scale key below 0.3 and no half-clear texel (the ship script refuses both).
- A played fight, not just the self-test, before calling it done.
