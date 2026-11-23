# F1 racer, session 3: rig and pose test

Made by `python tools/art/mounts/racer_s3.py`, from the session 2 design lock (`racer_s2.py`). Sheet:
[poses.png](poses.png) (session 2 next to the finished rig, then every clip with the rider). Numbers:
[report.json](report.json); pivots: [pivots.md](pivots.md); checks: [checks.txt](checks.txt). Review model
(flat colours, never shipped): `racer_mount_rig.bbmodel`, also in `run-mythic-b/plugins/BetterModel/models`.

## What changed (the look didn't)

- **Draw cost 94 -> 52 displays.** BetterModel draws a bone as one display, plus one for every cube angle it can't keep
  in the bone's item model (only single turns of 0, 22.5 or 45 degrees fit). Two steps:
  - Each cube's turn is rewritten in its simplest equal form. A box looks the same after a quarter turn about its own
    axes with its sides swapped, so a nose piece stored as "178 degrees about x" is really "-2 degrees".
  - Turns within 4 degrees of a legal one are set to it.

  What's left is the chassis (42): the halo, wishbones, mirror stalks and the sloped nose and cover, whose angles are
  the car's shape. The four wheels are one display each.
- **Flicker 606 -> 0.** Faces that share a plane flicker in game.
  - The wheel's discs were layered: the rim half a texel proud of the tyre, the hub one texel, and the tyre's eight
    bars each a little narrower than the last.
  - The resolver nudged 50 other parts apart by fractions of a texel.
- **Largest change to any cube corner:** 0.89 units, on the hubs (widened on purpose). Everything else moved less.
- **Seat pad:** a dark cushion. `p_seat` is drawn too, so it shows in an empty cockpit.

## In BetterModel (server b, 2026-11-21)

- **Build:** loads clean. 33 of 33 models loaded, no warnings. The pack has 52 model parts for `racer_mount_rig`,
  exactly the count above.
- **Clips:** `parked`, `full_lock_left`, `full_lock_right`, `straight-line_mode`, `braking`, `launch` (held poses), and
  `roll` (the four wheels turning a full circle a second, looping) to check that the sixteen-sided tyres don't wobble
  as they spin.
  In game: `/bm test racer_mount_rig roll`.
- **Not checked headless:** BetterModel doesn't play animations with nobody online, so the clips' motion needs a look
  in game.

## Checks on the finished rig

- rider: 0 of 6452 surface points poke out of the body; 0 head points inside the car
- front tyres at full lock, left and right: touch nothing
- **Pivots:** the three flagged in pivots.md are fine.
  - `chassis` is the centre it pitches and rolls about, at axle height in the middle of the wheelbase.
  - The front flaps turn about x. Their pivots sit on that axis, on the car's centre line, where the fixed middle
    section is.

## For later sessions

- **Session 4:** the tyre bars, rims and hubs of all four wheels share one set of UVs; the sidewall is painted on the
  rim's ring.
- **Session 7:** `roll` becomes the drive clip, timed to the driving speed like the Subawu's wheels.
