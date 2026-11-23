# F1 racer, session 1: concept and silhouette

Built by `tools/art/mounts/racer_concepts.py` (run from the repository root). Each take has two rows: parked, and
driving (a seated player in vanilla's riding pose, front wheels steered 14 degrees, B's flaps open). Views: three-
quarter, side/front/top silhouettes, rear, a player's eye, the cockpit.

[compare.png](compare.png) shows all three side by side.

| Take | Size (blocks, w x h x l) | Cubes | What it is |
|---|---|---|---|
| [A, Ground Effect](take_A.png) | 2.0 x 1.0 x 5.1 | 201 | the 2022-25 cars: long wheelbase, wheel covers, winglets over the front tyres, four-element front wing, downwash sidepods, shark fin, beam wing |
| [B, Active Aero](take_B.png) | 1.9 x 1.0 x 4.8 | 207 | the 2026 cars: shorter and narrower, no covers or beam wing, slim high-inlet pods; front and rear flaps open flat when driving |
| [C, Arcade](take_C.png) | 2.3 x 1.2 x 4.4 | 189 | stylised for Minecraft: short wheelbase, big tyres, 2-unit wings and halo, chunky pods and airbox, red hub nuts |

Shared findings:
- At 1:1 with the rider's hips 1 unit above the ground, the vanilla rider's head sits inside the halo and the legs
  are hidden in the tub: no scaling up needed.
- Sixteen-sided tyres from eight bars read round; the first octagon attempt read as gears.
- A full-length floor read as a skateboard; the floor now starts at the sidepods.

Open questions for the pick:
1. Which take (or a mix, e.g. B's body with C's chunkier tyres and wings)?
2. Wheel covers (A) or open rims?
3. Should the flaps open while driving (B) — it becomes an animation in session 7?
