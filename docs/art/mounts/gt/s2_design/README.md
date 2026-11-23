# GT convertible, session 2: design lock

Made by `python tools/art/mounts/gt_s2.py`, from session 1 take 3 (`gt_take3.py`, the lofted body; take 2 was
`gt_take2.py`).
- **Sheets:** [design.png](design.png) (the bind pose, the bone map, the click box) and [poses.png](poses.png) (five
  key poses with four riders); [ends.png](ends.png), the front and rear close up
  (`python tools/art/mounts/gt_ends_views.py`).
- **Data:** bones in [parts.md](parts.md), sizes in [stats.json](stats.json), checks in [checks.txt](checks.txt).
- **Rig** (flat colours): `design/gt_mount.bbmodel`.
- **Before rigging:** take 3's sheet [../s1_take3/sheet.png](../s1_take3/sheet.png); take 2's
  [../s1_take2/sheet.png](../s1_take2/sheet.png).

## How the shape got here

1. **Session 1:** the user picked A, but found it too blocky, "the hood especially; the real car has curve".
2. **Take 2:** a curved hood and deck. The surface's height is the side line plus a cross-section (a centre dome,
   ridges along the fenders, rolled-off shoulders), so every panel is flat and meets its neighbours without steps.
3. **First session 2:** the user said "the sides look a little funny, especially the front; still too rectangular
   from above". Take 2 was boxes with a curved lid.
4. **Take 3:** the whole body is a loft: about 30 cross-sections from the nose to the tail, skinned with thin panels,
   each fitted to its four corners.
   - **In plan, the width follows the M8:**

     | Where | Half width (m) |
     |---|---|
     | nose | 0.70 |
     | front fenders, swelling over the wheels | 0.955 |
     | waist at the doors | 0.915 |
     | rear haunches, swelling again | 0.958 |
     | tail, tapering | 0.78 |

   - **Each section is rounded:** the sill tucks in, the side bulges, and the shoulder rolls over into the top.
     Fender ridges and the hood dome sit on top.
   - **Arches:** rounded openings, with dark inner wheel wells.
   - **Cabin opening:** the sections stop at the door tops and turn down into the cabin.
   - **Details on the narrower ends:** the headlights sit flush along the nose's tapered corners. The grille,
     intakes, taillights and pipes moved inward with the taper.
   - **Steering fixes, found by the clip check:** the front arches are longer and higher, the floor is narrower
     round the front wheels, and the skin is thinner (0.045 m). The steered tyres clear everything.

5. **The ends, redone:** the user said the front and rear bumpers no longer looked like the M8, "making sure the
   headlights and grille are correct". The nose and tail had been flat slabs with boxes on them.
   - **Curved ends:** near the nose and the tail every loft point is pushed along the car by a smooth offset. The
     corners pull back in plan, so the ends are round from above. The chin juts out under a grille that leans back,
     and the rear bumper tucks under the boot lid.
   - **Fascias:** each end is now a curved face that uses the same offset, so it meets the side skin edge to edge.
     Every detail sits on that face.
   - **Front:**
     - The twin kidney grille, wider than tall and wider at the bottom, under the hood edge. Each kidney has a dark
       mesh, a chrome frame standing proud of it (joined in the middle) and four pairs of vertical slats.
     - The wedge headlights: deep beside the grille, tapering to a point as they wrap round the corner. Each has a
       dark lens, two L-shaped day lights (one per module) and a blue accent.
     - The big outer intakes, framed in black, each with a body-coloured vertical blade and an air-curtain slot
       outside it.
     - The wide lower intake, and a carbon splitter jutting out under the chin.
   - **Rear:**
     - Slim taillights, deeper at the outer end, with an L-shaped light bar inside, wrapping round onto the fenders.
     - A carbon spoiler lip on the boot lid, the boot's shut line under the lights, and a blank plate recess.
     - A carbon diffuser with fins, four round pipes in two pairs at its outer ends, and red reflectors at the
       corners.
   - **Fixes found on the way:**
     - The wheel well's ceiling was a flat plate at the arch's top that poked out of the front fenders as a dark
       plank. It now follows the arch.
     - The side line and hood profile were smoothstep curves, flat at every point, so the hood rippled in rows.
       They are smooth monotone curves now.
     - The hood's power dome rises gently instead of stepping up.
     - Skewed panels on the curved ends are fitted along their longer edge, so their corners overhang the least.

## One model

| Model | Cubes | Bones | Size (blocks, incl. mirrors) | Click box |
|---|---|---|---|---|
| `gt_mount` | 816 | 14 | 3.08 wide x 1.95 tall x 6.95 long | 2.68 x 1.4 x 6.81 |

**Bones:**
- **`chassis`:** pivoted at axle height in the middle of the wheelbase. It holds everything sprung: the body, cabin
  and details. Inside it:
  - `steering_wheel`: the driver's, front left, since the car is left-hand drive like the real one.
  - `glow_head` and `glow_tail`: the headlights and taillights, so later sessions can light them at night and as
    brake lights.
  - `p_seat` (the driver, front left), `p_seat2` (front right), `p_seat3` (rear left) and `p_seat4` (rear right):
    BetterModel seat bones with pads.
- **Front wheels:** `steer_fl` / `steer_fr` (the knuckles) > `wheel_fl` / `wheel_fr` (the spin).
- **Rear wheels:** `wheel_rl` / `wheel_rr`.
- **`ob_hitbox`:** added on export.

**Sizes snap to thirds of a unit:** the paint will be at 48 texels a block (3 a unit), so faces stay whole texels.
Whole units opened gaps between the curved panels.

## Checks (on the snapped rig)

- **Riders:** 0 of 23,720 surface points poke out of the body outside the cabin; no head point inside the car.
- **Full steering lock, left and right:** the front tyres touch nothing.
- **Ground clearance:** the body's lowest point (now the splitter) is +2.4 units parked and +1.6 at the deepest
  pose (launch).

## Key poses

| Pose | When |
|---|---|
| parked | no driver |
| full lock left / right | front wheels 25 degrees, steering wheel 90, body rolls 1.5 degrees to the outside |
| braking | nose down 1 degree |
| launch | nose up 1.2 degrees |

## For later sessions

- **Session 3, draw cost:** 816 cubes now: the lofted skin is about 400 panels at their own angles, and the curved
  ends with their details add about 300 more. Session 3 measures the display
  count on server b. If it's too high, neighbouring panels get shared angles: one per section edge along the car.
- **Session 3:** check the driver's real first-person view in the game client. On the racer it was about 7 units
  lower than the riding pose predicts.
- **Faceting:** small steps remain where the hood meets the front corners and on the rear's upper corners. Paint and the game's flat lighting soften it; more
  sections there are the fix if it still shows.
- **Session 4 on:** the livery (the user: not yet).
