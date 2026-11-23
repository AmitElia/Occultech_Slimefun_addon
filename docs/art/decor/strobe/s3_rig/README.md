# Strobe, session 3: rig and in-game spike

Made by `python tools/art/decor/strobe_s3.py [install]` (from the repository root). The moving head locked in session
2, rigged for BetterModel, loaded on test server b and checked with a real 26.2 client (2026-11-23). The casing
colours are flat placeholders; painting is sessions 4-5.

## The rig

| Bone | What | Moves |
|---|---|---|
| `base` | the box, feet, buttons, grips, plugs | no |
| `glow_screen` | the cyan screen, full-bright | no |
| `yoke` | the pan bearing, crossbar, arms, hubs, knobs | pans about the vertical axis through the turret |
| `head` (in `yoke`) | the octagonal drum, ribs, back plate, bezel, tilt motors | tilts about the axis through the arm tops |
| `glow_lens` (in `head`) | the lens, full-bright | with the head |
| `glow_beam` (in `head`) | the beam: two crossed flat plates, 6 blocks long, with a soft wedge texture | with the head |

- **The hung model** is the same bones under a `mount` bone turned half a turn about z (models `strobe_*_ceiling`).
- **Origin:** the block's floor centre. Hung, the base sits against the top of the block.
- **Display cost:** 6 per strobe, one per bone (`mount` has no cubes and costs nothing).
- **Diagnostics:** `strobe_diag_long` and `strobe_diag_short` (a 12-unit beam) hold the head at a raw +45 degree key.
  They're for checking the lens and beam against each other.

## The user's rule: the beam faces away from its surface

On a floor the head sweeps upward; hung from a ceiling it sweeps downward. The tilt stays between 20 and 160
degrees above the base (over the top, never towards the surface it's mounted on). The hung model is the floor model
turned over, so one rule and one set of clips covers both.

Shots: [ingame_floor_lens_and_beam.png](ingame_floor_lens_and_beam.png) (the lens lit where the beam starts, beams
rising; hung beams falling behind) and [ingame_hung_lens_and_beam.png](ingame_hung_lens_and_beam.png).

## The bug the user spotted: the lens on the far side of the beam

After the first run, the user saw that the lit end of the head was on the opposite side from where the light came
out. Two things were wrong, both in the export, not in BetterModel's handling of big models:

- **The octagons were exported as slabs.** Each octagonal part (drum, ribs, bezel, lens, back plate) is four boxes
  turned 45 degrees apart about the beam axis. They were built with a general frame whose angles fall into gimbal
  lock for a bar along z, so all four came out with the same turn.
- **Those 90-degree-yawed pieces landed on the wrong side.** BetterModel placed them opposite the plain boxes, so
  the lens sat behind the pivot while the beam (plain boxes) came out in front:
  [ingame_bug_beam_from_back.png](ingame_bug_beam_from_back.png). The short beam did the same, so it wasn't the
  beam's size.
- **The fix:** every octagon is now four boxes laid along its axis and turned about that axis alone (0, 45, 90, 135
  degrees). The head draws as a real octagon, and the beam leaves the lens:
  [ingame_fixed_held_pose.png](ingame_fixed_held_pose.png).
- **A rule for later sessions:** build parts with one-axis turns. Never use a general frame that puts a box's own x
  on the z axis.

## What the game showed

- **BetterModel turns bones about x the other way to Blockbench.** With the lens and beam agreeing, a held +45 degree
  key points the lens down. The clip writes tilt keys negated (`TILT_SIGN = -1`). Bones under the turned `mount`
  follow it correctly, so the hung model needs no special keys.
- **The soft beam wins.**
  - The half-clear wedge (t1) reads as a smooth, glowing shaft that fades out along its length. The dithered one (t2)
    reads as scattered dots: [ingame_beams_crossing.png](ingame_beams_crossing.png).
  - Over 16 frames of beams sweeping across each other, the hung beams and the fixtures, nothing behind a t1 beam was
    cut out. The checklist's depth problem (half-clear texels hiding what's behind them) didn't show here.
  - Session 7 rechecks it with the real programs.
- **The beam stays drawn with the fixture off-screen:** [ingame_fixture_offscreen.png](ingame_fixture_offscreen.png).
- **Colour by tint works.** One white beam texture, tinted per bone from a skill (`tint{p=glow_beam;color=...}`): red,
  green, blue, magenta, amber and back to white ([ingame_tint.png](ingame_tint.png)). So the beam colours need no
  extra models.
- **Flashing by part visibility works.**
  - `partvisibility{p=glow_beam}` and `{p=glow_lens}`, 4 ticks dark and 3 lit (2.9 flashes a second), switch cleanly
    from frame to frame: [ingame_flash.png](ingame_flash.png).
  - No scale keys were needed (the checklist forbids scales near zero).
- **Glow:** the lens, screen and beam stay full-bright at night (`glow_` bones, light emission 15 in the item models).
- **The 6-block beam is fine.** Item models are limited in size, so BetterModel shrinks the beam's model and scales
  the display back up. The UV directions survived.

The crossing, off-screen, tint and flash shots were taken before the octagon fix (the head was still slabs). What
they show about the beam holds.

## Problems found

- **Looking straight down a beam, it disappears.** Both crossed plates are then seen edge-on. A real beam would show
  a bright glare there. For session 5: a glare on the lens (a small full-bright disc or a billboard).
- **The beam is a little dim.** Its core peaks at alpha 170. Session 5 can raise the core near the lens.
- **Beams go through walls and floors,** as planned in session 2.
- **Test only, not for the shipped block:**
  - Any damage to a Mythic carrier mob disconnects the 26.2 client. The health update lands on one of BetterModel's
    displays ("Invalid entity data item type for field 9 on entity ItemDisplay").
  - The hung cow carriers suffocated in the ceiling. The test carriers are now invincible, and the hung ones are
    chickens.
  - The shipped strobe is an Occultech block (a prop with no carrier, like the lava lamp), so this doesn't apply to
    it.

## Checked offline

[preview_textured.png](preview_textured.png) and [preview_side.png](preview_side.png): the textured rig rendered with
Minecraft's face orientation. The wedge starts at the lens on every face of both plates.

## For later sessions

- **Session 4:**
  - the atlas for real: casing zones, lens, screen, and the beam wedge kept as its own strip;
  - octagons stay one-axis turns.
- **Session 5:** the beam's falloff and brightness, plus the lens glare.
- **Session 7:**
  - programs as clips;
  - tilt keys go through `TILT_SIGN` and stay within 20 to 160 degrees;
  - flashes and colours come from code (part visibility, tint), not clips.
- **Session 8:**
  - floor or ceiling is picked from the face the item is placed against;
  - the light block stays steady; it doesn't flash.
- **Server b holds the test rigs:**
  - `strobe_t1`, `strobe_t2`, their `_ceiling` models, `strobe_diag_*`, and the pack `StrobeTest`;
  - park them before b's build.zip is used for the Occultech pack.
