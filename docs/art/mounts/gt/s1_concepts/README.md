# GT convertible, session 1: concept and silhouette

Made by `python tools/art/mounts/gt_concepts.py` (from the repository root). The car is built from the M8
Competition Convertible's real measurements (car metres) at 1.4x. Each take is shown parked and with four seated
players (driver front left), from seven views: hero, the side, front and top silhouettes, rear, a player's eye and
the cabin.

Side by side: [compare.png](compare.png). One sheet each: [take_A.png](take_A.png), [take_B.png](take_B.png),
[take_C.png](take_C.png).

| Take | Size (blocks, w incl. mirrors x h x l) | What it is |
|---|---|---|
| **A, True to the car** | 3.2 x 1.95 x 7.2 | The M8's proportions: a long hood with a raised dome and two vents, the cabin far back, a short raked windscreen, a short flat tail. A wide twin grille, slim wrap-around headlights, big intakes with a blade each, a side gill, a door scoop, four seats with humps behind, L-shaped taillights, quad tailpipes. Grey paint, tan leather. |
| **B, The matte concept** | 3.2 x 1.8 x 7.2 | The user's picture: matte black with red accent lines (splitter, intake blades, sills, a shoulder line, gill bar), a lower windscreen, wider hood vents, red seats. |
| **C, Low GT** | 3.4 x 1.75 x 6.7 | Wider and lower, bigger wheels (0.76 m), shorter overhangs: a squatter stance that reads from further off. |

## How it's built

- **Body:** a core between the wheels, side panels around real wheel-arch openings, and an upper body whose top
  follows the hood and deck lines.
- **Smooth, not stepped:** the hood and deck are sloped caps, so their lines are smooth slopes rather than stairs.
  Every upper edge has a 45-degree chamfer that follows the slope. The nose and tail corners are cut back in plan.
- **Riders:** the cabin is open and holds four seats. Four vanilla riders fit, heads and shoulders above the doors,
  as in the real car with four aboard.
- **Logos:** none. No BMW roundel, name, M badges or stripes; the twin grille is a plain split grille.

## Known for session 2

- **The fronts are the boxiest part:** the bumper corners and grille surround need softer forms, and the headlights
  should sit flush in the corners.
- **The first-person view:** the eye sits about 7 units lower than the riding pose predicts (learned on the racer).
  The windscreen header and the mirrors get checked from the real driver's eye.
- **No blueprint overlay:** no free orthographic blueprint exists, so the proportions are checked against the
  official dimensions rather than a photo underlay.
