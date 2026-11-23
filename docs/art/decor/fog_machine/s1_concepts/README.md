# Fog machine, session 1: concept and silhouette

Made by `python tools/art/decor/fog_concepts.py` (from the repository root). Each take has five views:
- the machine alone, three-quarter;
- a side silhouette;
- clay next to a player;
- with its fog;
- with its fog at night.

The fog is one still moment, drawn as see-through blobs. The real effect is session 2's job, in game.

Side by side: [compare.png](compare.png). One sheet each: [take_A.png](take_A.png), [take_B.png](take_B.png),
[take_C.png](take_C.png).

| Take | Size (blocks, w x h x d) | The machine | Its fog |
|---|---|---|---|
| **A, Stage fogger** | 0.64 x 0.69 x 0.93 | The classic DJ box: black, a carry handle, a lit panel (two LEDs and a screen), side vents, a fluid window, a chrome nozzle low on the front. | A **jet**: it billows out of the nozzle, rises a little, and settles into a low cloud 2 to 3.5 blocks ahead. The most "party". |
| **B, Dry-ice chiller** | 0.82 x 0.58 x 0.77 | A squat white cooler with a blue lid, latch and grips, a dial and an LED. A wide dark slot at its foot, frosted on top. | **Low fog**: heavy fog pours out of the slot and rolls along the floor in a wide, flat fan, under knee height, about 3 blocks out. The most "stage show". |
| **C, Cauldron fogger** | 0.84 x 0.66 x 0.76 | The occult take, fitting Occultech: a black iron cauldron on three short legs with ear handles, full of glowing green brew. | **Spilling fog**: a glowing haze over the brew, tongues of fog over the rim sliding down the sides, pooling in a ring round its feet. Fog all around it rather than in one direction. |

Colours are placeholders. Session 6 makes the fog colour a variant, tinted like the strobe's lights.

## Notes

- **The fog decides more than the box.**
  - A needs a jet that moves fast and then slows and spreads.
  - B needs a layer that stays flat on the floor.
  - C needs fog that falls from the rim, then pools.
  - Session 2 tries particles, see-through fog sprites that always face the player, and a mix, and the pick
    decides how far each look can go.
- **Direction:**
  - A and B blow one way (the front), so placement faces matter (the way the player faces when placing).
  - C spills all round, so it doesn't care which way it faces.
- **Size:** all three fit in one block (a barrier click box, like the lamp and the strobe).
- **Cubes without fog:**
  - A: 27 and B: 14 (box shapes are cheap);
  - C: 111 (the round pot, eight-sided like the lamp's first takes).
