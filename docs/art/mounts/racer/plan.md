# F1 racer mount: plan

A rideable modern Formula 1 car, built like the Subawu (a model worn by a carrier mob, BetterModel seats, rolling
wheels, engine sounds), but modelled in code like the bosses (`tools/art/mounts/racer_*.py`) so the proportions are
measured, not eyeballed. Working id: `racer_mount`.

## References

What makes a modern F1 car read at a glance, in order of importance (these are the parts every session protects):

1. **Exposed wheels, huge next to a tiny body.** 18-inch rims, low-profile tyres about 0.72 m tall; rear tyres wider
   than the front. The wheels are the silhouette.
2. **The halo.** A thin titanium hoop over the cockpit on one centre pillar. Nothing else says "modern F1" as fast.
3. **Airbox over the driver's head** flowing into a narrow engine cover that drops to the rear crash structure.
4. **A low nose on a wide multi-element front wing**, elements stepping up and back towards the endplates.
5. **Sidepods with a deep undercut** and a downwash ramp (2022-25) or slim high-inlet pods (2026).
6. **Tall rear wing**: two elements between big endplates, the flap opening flat on the straights (DRS / 2026's
   straight-line mode). A gift for animation.
7. **Wishbones and push/pull rods** to the wheels: thin dark lines, the "insect legs" that make it look engineered.
8. **The floor** with edge lips and a diffuser; a red rain light low at the back.

Real numbers used (2026 rules, 2022-25 in brackets): length about 5.4 m (5.6), wheelbase 3.4 m (3.6), width 1.9 m
(2.0), height about 0.95 m, ride height a few cm. At 1 block = 1 m the car is 5 blocks long and 2 wide: the same
footprint as the Subawu.

Look references to study (shape only, never copy a team's car, livery or sponsors): the FIA's published 2022 and 2026
show cars, onboard and top-down broadcast shots for the halo and cockpit, and blocky vehicle models in the
Blockbench gallery for how others handle round wheels and thin wings in cubes.

**IP rule:** generic F1 shape is fine; the livery is our own. No real team colour schemes, logos, sponsor or driver
names, numbers in a team's style, or the F1 logo. Sponsors are the server (Adults Night Out: its mug and "ANO"),
Occultech, and invented names (user, 2026-11-21).

## Craft rules for this model

- **Scale 1.4x** (22.4 units a car metre, the user asked for bigger after take 1). The rider stays vanilla size, so
  the cockpit is built round the riding pose: wider than his arms, legs under the dash, the eye above the halo's hoop.
  `racer_take2.py check()` must report no rider point outside the body and no tyre contact at full lock.
- **Round wheels from cubes:** a sixteen-sided tyre is eight bars across the flats, each turned 22.5 degrees
  (fills completely, 8 cubes); rims are eight-sided (4 cubes). Wheels are their own bones so they roll and steer.
- **Thin parts stay at least 1 unit** (wing elements, wishbones, halo): thinner disappears at 20 blocks.
- **Shape is geometry, detail is texture:** wing slots, carbon weave, tyre lettering, panel lines and the number are
  painted. Cut any cube that blurs at 10 blocks.
- **Texel density:** cube sizes stay whole units (16 a block). The paint is at 48 texels a block (3 a unit, the
  user asked for higher resolution in session 5), on one power-of-two atlas per paint job.
- **Livery palette:** two main colours plus one accent, carbon black for the aero; the tyre sidewall stripe is a
  colour code (soft/medium/hard) and can become a variant.
- **No half-clear texels** (BetterModel depth flicker); the halo and mirrors are opaque.

## Sessions

Same gates as the boss sessions ([boss-art-sessions.md](../../../boss-art-sessions.md)), retargeted for a vehicle:

| # | Session | Delivers | Status |
|---|---|---|---|
| 1 | Concept and silhouette | three takes as blockouts, parked and driving with a seated rider; silhouettes front/side/top | approved 2026-11-21: take 2, B at 1.4x ([s1_concepts](s1_concepts/README.md), [s1_take2](s1_take2/README.md)) |
| 2 | Design lock and blockout | chosen take refined; whole-texel cubes; bone plan (chassis, 4 wheels, 2 steering knuckles, front/rear flaps, steering wheel); seat bones, click box; cube budget | approved 2026-11-21: one rig, 13 bones, 214 cubes, six key poses ([s2_design](s2_design/README.md)) |
| 3 | Rig and pose test | bbmodel export, loads in BetterModel on server b; poses: parked, full lock left/right, flaps open, suspension squat | approved 2026-11-21: 52 displays (from 94), no flicker, builds clean in BetterModel on server b; six pose clips and a wheel roll ([s3_rig](s3_rig/README.md)) |
| 4 | UV and material zones | atlas, flat zones (body, carbon, tyre, rim, halo, glow), value check | approved 2026-11-21: one 512 x 256 atlas, 11 zones, value check clean, builds on server b ([s4_uv](s4_uv/README.md)) |
| 5 | Livery painting | our own livery (2-3 options to pick from), carbon weave, tyre sidewall text, panel lines, number board | approved 2026-11-21 (round 3): all three paint jobs (Eclipse 13, Sunset 21, Arcane 66) at 48 texels a block (1024 x 1024 atlases, the user asked for higher resolution), sponsor decals in a 5x7 font, the server's mug from its own pixel art ([s5_paint](s5_paint/README.md)) |
| 6 | Polish and variants | livery colour variants (tint bones), tyre compound stripe, brake glow and rain light, night readability | approved 2026-11-21: tyre compound rings (tyre_*) and glowing brake windows (glow_brake_*) as tinted planes that roll with the wheels, rain-light blink tints, a glowing halo for Arcane; night and 20-block checks; 60-61 displays, built on server b ([s6_variants](s6_variants/README.md)) |
| 7 | Animation | wheel roll matched to speed, steering, chassis rumble, flaps opening above a speed, launch squat, exhaust | approved 2026-11-21: park, drive (wheels roll at 10.47 b/s), steer, DRS, brake, launch; tints played by skills; lit GIFs ([s7_animation](s7_animation/README.md)) |
| 8 | Mythic pack and in-game | carrier, seat, driving speed, engine/gear sounds, zip like `dist/subawu-mount.zip`; real-client ride test | shipped 2026-11-21: RACER_ECLIPSE / _SUNSET / _ARCANE (pig carriers, Scale 1.8), sensor-driven lift so no part enters a step, invincible; ridden with a real client on server b; dist/racer-mount.zip ([s8_ship](s8_ship/README.md)) |

