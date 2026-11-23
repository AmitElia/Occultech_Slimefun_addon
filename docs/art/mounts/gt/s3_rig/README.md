# GT convertible, session 3: rig and pose test

Made by `python tools/art/mounts/gt_s3.py`, from the session 2 design lock (`gt_s2.py`).
- **Sheets:**
  - [poses.png](poses.png): session 2 next to the finished rig, then every clip with four riders.
  - [compare.png](compare.png): the look at three angle tolerances (`--compare`).
  - [ingame.png](ingame.png): the driver's seat in the real client.
- **Data:** numbers in [report.json](report.json), pivots in [pivots.md](pivots.md), checks in
  [checks.txt](checks.txt).
- **Review model** (flat colours, never shipped): `gt_mount_rig.bbmodel`, also in
  `run-mythic-b/plugins/BetterModel/models`.

## Draw cost: 534 -> 149 displays

BetterModel draws a bone as one display, plus one for every distinct cube turn it can't keep in the bone's item model.
Only single turns of 0, 22.5 or 45 degrees fit. The racer got from 94 to 52 with its pass. The GT's lofted body is
hundreds of panels each at its own angle, so it needed three steps:

1. **The racer's pass:** each turn is rewritten in its simplest equal form, and near-legal turns are snapped. This
   brought it to 349.
2. **Details lie flat:** every detail on the curved ends (a kidney with its frame and slats, a headlight with its day
   lights, an intake with its blade, a taillight, the plate and so on) now lies on the face's tangent plane at its
   centre, as one turn.
   - The ends are convex, so a tangent plane never dips into the skin. Across a detail it floats a few millimetres
     off it at most.
   - Slanted frame edges become small steps, as pixel art draws them.
   - The wide ones (the diffuser, the shut line) get one plane per column.
3. **The body skin shares turns** (`share_angles`): panels whose turns are within 6 degrees share one. Each panel is
   refitted in the shared turn round its own corners: its size in the plane comes from its corners, and its outer
   face goes to the innermost of its old corners. So a shared turn can sink a panel a little, but never lifts it
   through the details lying on the skin.

| Tolerance | Displays | Look |
|---|---|---|
| 4 degrees | 178 | same as session 2 |
| **6 degrees (chosen)** | **149** | same, a few more steps at the rear's upper corners |
| 8 degrees | 127 | visible shingles on the rear and the corners |

- **Where the 149 go:** the chassis has 134: about 100 shared skin turns, the rest details, the cabin and mirrors. The
  lights have 6, the four seats 4, the steering wheel 1 and the wheels 1 each.
- **Compared with the other models:** the shipped bosses run 24 to 100 (one is 215), and the racer is 52. The GT is
  the heaviest mount. Its smooth body is what costs.

**Flicker:** 1206 pairs of faces sharing a plane before, 0 after; the resolver nudged 314 parts by fractions of a
texel.

## In game (server b, 2026-11-22)

- **Build:** loads clean, 36 of 36 models. The pack holds 149 model parts for `gt_mount_rig`, exactly the count above.
- **Review mob:** `GT_REVIEW` (pack `GtReview` on server b only): a pig wearing the rig, at Mythic Scale 1. BetterModel
  draws the model times the carrier's scale, so session 8 divides the model by the ship scale, as the racer did.
- **Driver's view, in the real client** ([ingame.png](ingame.png)):
  - **Seat unraised:** the eye sits level with the dash, so the dash and the windscreen fill the view.
  - **Seat +6 units:** the hood is in view, but the windscreen header hangs across the top of the view.
  - **Seat +3 units (chosen, `SEAT_RAISE`):** a clear view over the dash, through the glass and down the hood. The
    header is out of sight and only the left A-pillar shows.
- **The glass was opaque:** the shared flat-colour atlas wrote every material fully opaque. `gt_s3.py` keeps each
  material's alpha, so the windscreen is see-through.
- **Rider:** seated upright in the front-left seat, head above the windscreen line, body inside the car (third person).

## Clips

`parked`, `full_lock_left`, `full_lock_right`, `braking`, `launch` (held poses) and `roll` (the four wheels turning a
full circle a second). Every clip is `override`, because untouched bones freeze otherwise (found on the racer). The
clips' motion wasn't played in game this session: `/bm test gt_mount_rig roll` shows it.

## Checks on the finished rig

- **Riders:** 0 of 23,720 points poke out of the body outside the cabin; no head point inside the car.
- **Full lock, left and right:** the front tyres touch nothing.
- **Ground clearance:** the lowest point is +2.4 units parked and +1.6 at the deepest pose.
- **Pivots:** `glow_head` and `glow_tail` are flagged. They are light groups that never turn, so their pivots don't
  matter.

## For later sessions

- **Session 4 (UV):** the shared skin turns change nothing for UVs. Panels at one turn can share texture space.
- **Session 7:** `roll` becomes the drive clip, timed to the speed ladder.
- **Session 8:**
  - Bake the model at 1/1.8 for the pig carrier.
  - Keep `SEAT_RAISE = 3` (check again after the scale change).
  - Add the three passenger seats, tracked by the pack as on the Subawu.
