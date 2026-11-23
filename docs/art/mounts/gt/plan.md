# Grand tourer convertible mount: references and plan

The user asked (2026-11-22) for a new car model that looks like the BMW M8 Competition Convertible, after the F1 racers
(docs/art/mounts/racer/). It is built the same way:
- modelled in code;
- fitted round a seated vanilla player;
- textured at 48 texels a block;
- shipped as a MythicMobs + BetterModel mount with the racer's step sensors, invincibility and silent console.

Working id: `gt_mount`.

**IP rule:** the car may look like the M8 (its proportions and design language), but it carries no BMW roundel, no
BMW or M8 name, no M badges or tricolour stripes, and no real number plate. The decals stay our own: the server's ANO,
Occultech, invented names. This follows the racer rule.

## The real car (F91 M8 Competition Convertible, 2020; facelift 2022)

| | |
|---|---|
| Length / width / height | 4,867 / 1,907 / 1,353 mm (2,137 mm wide with mirrors) |
| Wheelbase, track | 2,827 mm; 1,623 mm front, 1,632 mm rear |
| Ground clearance | about 114 mm |
| Wheels | 20-inch, star-spoke (813 M); tyres 275/35 front, 285/35 rear |
| Engine | 4.4 l twin-turbo V8, 460 kW (625 hp), 0-100 km/h in 3.3 s |
| Body | 2+2 seats, fabric soft top (black or three Individual colours), folds under a tonneau behind the rear seats |

## What makes it read (every session protects these)

1. **Long hood, cabin set far back:** the front wheels sit well ahead of the A-pillar, the windscreen is short and
   steeply raked, and the rear deck is short and flat.
2. **A twin grille, wide and low**, split in the middle, with vertical bars, flanked by slim, angry headlights with
   twin light signatures.
3. **A muscular front bumper:** big outer intakes, each with a vertical blade, a wide lower intake and a sharp
   splitter.
4. **The hood:** a raised central power dome with two slim vents. The Competition reads as aggressive, not soft.
5. **The side gill:** a vent with a chrome or black bar just behind the front wheel arch, where the shoulder line
   starts. A shoulder line rising to the rear lights, and a deep scoop low in the door.
6. **Top down:** four individual seats in two rows, the rear seats' headrest humps and a flat tonneau.
7. **The rear:** slim L-shaped taillights wrapping into the fenders, a small spoiler lip on the boot, a diffuser,
   and four big round tailpipes (two each side).
8. **Big wheels** in the arches (20-inch star spokes, tight to the tyre) and the low stance.

The user's own picture is a concept render: matte black with red accent lines (splitter, side sill, intakes),
slim lights and a red-and-black interior. It is close in spirit to BMW's 2024 Concept Skytop (an M8-based two-seat
targa). The user liked it, so it is the first candidate for the paint.

## References to study (photos for shape only)

- NetCarShow gallery, M8 Competition Convertible (2020): front three-quarter, side profile, rear three-quarter,
  front, rear, interior, engine:
  https://www.netcarshow.com/bmw/2020-m8_competition_convertible/
- BMW M, M8 Convertible model page: https://www.bmw-m.com/en/all-models/overview-m-and-m-performance/bmw-m8-convertible-and-bmw-m8-competition-convertible/2022/bmw-m8-convertible-bmw-m8-competition-convertible.html
- BMW UK M8 exterior design brochure: https://m-brochures.bmw.co.uk/m8/exterior-design
- BMW Group press, M8 Competition facelift: https://www.press.bmwgroup.com/united-kingdom/article/detail/T0365542EN_GB/the-new-bmw-m8-competition-coupé-convertible-and-gran-coupé
- Dimensions: BMW UK technical data (https://www.bmw.co.uk/en/all-models/m-models/m8-competition-convertible/2019/technical-data.html),
  auto-data.net F91 facelift (https://www.auto-data.net/en/bmw-m8-convertible-f91-facelift-2022-competition-4.4-v8-625hp-xdrive-steptronic-sport-45472)
- BMW Concept Skytop, the user's picture's look: https://www.bmwblog.com/2024/05/24/bmw-skytop-debut-details-photos/,
  https://www.motor1.com/news/720943/bmw-skytop-convertible-concept/

No free orthographic blueprint turned up. The side profile photo plus the official dimensions above set the
proportions; session 1 lays the side photo under the blockout to check them.

## Carried over from the racer

- **Scale 1.4x:** the car is about 6.8 x 2.7 x 1.9 blocks. Session 1 checks a smaller scale too, since the cabin of
  a road car is roomier than an F1 tub.
- **Seats:** four, as in the real car, driver front left (left-hand drive) and three passengers, tracked by the pack
  itself as in the Subawu.
- **Rider fit:** a seated vanilla player has an upright torso and a wide body: the seats and doors are fitted round
  that, with the clip check from racer_take2.py. The first-person eye sits about 7 units lower than the pose
  predicts: plan the windscreen header and mirrors under the eye line.
- **Texturing:** 48 texels a block, whole-unit cubes, decals projected and tilted to their panels; lights as
  `glow_` bones; tyres with compound-free plain sidewalls, star-spoke rims.
- **Ship:** a pig carrier at Scale 1.8 (no one-block gaps, rider never in a block), step sensors with the lift, every
  clip `override`, the variable-speed ladder, sounds only with a driver, engine and turbo sounds (a deeper V8 burble
  than the racer), `hastag`-guarded tagging, `Collidable: false`.

## Sessions

| # | Session | Delivers | Status |
|---|---|---|---|
| 1 | Concept and silhouette | 2-3 takes (true to the M8, the user's matte-black concept, a lower GT), parked and with four riders; side photo overlay | approved 2026-11-22: A, then take 2 with a curved hood and deck ([s1_concepts](s1_concepts/README.md), [s1_take2](s1_take2/sheet.png)) |
| 2 | Design lock and blockout | whole-unit cubes; bones (body, 4 wheels, steering, doors?, roof/tonneau?); 4 seats, click box | shown 2026-11-22: one rig, 14 bones, 816 cubes, 4 seats, five poses, clip checks clean; the M8 ends redone ([s2_design](s2_design/README.md)) |
| 3 | Rig and pose test | BetterModel build on server b; poses | done 2026-11-22: 534 -> 149 displays (details flat, skin shares turns within 6 degrees), loads clean, driver's view clear with the seat +3 units ([s3_rig](s3_rig/README.md)) |
| 4 | UV and material zones | atlas at 48 texels a block; paint, glass, chrome, rubber, leather, lights | done 2026-11-22: 1024 x 1024 atlas, 5330 islands, 18 zones, value check clean, glass see-through, textured in game ([s4_uv](s4_uv/README.md)) |
| 5 | Paint | the chosen colour scheme(s), interior leather, lights, grille, our own decals | approved 2026-11-22: the user's Isle of Man-style green, gloss black kidneys, honeycomb intakes, bronze wheels; bigger, higher headlights wrapping onto the fenders; face skin cut round every detail; then one continuous headlight ribbon and the iconic kidney outline; 179 displays ([s5_paint](s5_paint/README.md)) |
| 6 | Variants | colours (tint or separate models), brake lights, headlights at night | approved 2026-11-22: green (main), matte black with red accents, grey as separate models; glow_tail tinted running/braking; brows full-bright at night; 179 displays ([s6_variants](s6_variants/README.md)) |
| 7 | Animation | wheels and steering, suspension, optional roof folding | approved 2026-11-22: park, drive (10.3 b/s), steer_left/right, brake, launch; all override, no built-in names; played in game on server b ([s7_animation](s7_animation/README.md)) |
| 8 | Mythic pack and in-game | ridden with a real client, as the racer | shipped 2026-11-22: GT_GREEN/BLACK/GREY, four seats, speed ladder 4.5-15 b/s, step lift, lights, V8 sounds; driven with two real clients ([s8_ship](s8_ship/README.md), dist/gt-mount.zip) |
