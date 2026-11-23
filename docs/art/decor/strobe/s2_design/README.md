# Strobe, session 2: design lock and blockout

Made by `python tools/art/decor/strobe_s2.py` (from the repository root). The user picked take A, the moving head
(2026-11-23).

| Sheet | Shows |
|---|---|
| [design.png](design.png) | three-quarter, from behind, front, side, clay with a player |
| [rig.png](rig.png) | the pivots (magenta), the head's swing circle (cyan) and the one-block click box (yellow) |
| [poses.png](poses.png) | level, up 45, straight up, down 30, panned 60 and up 30, over the top |
| [show.png](show.png) | the locked beam at night, on the floor and hung from a ceiling |

The numbers are in [checks.txt](checks.txt), which the script writes and asserts.

## What's locked

- **It fits one block, in every pose.** At rest it is 0.83 x 0.86 x 0.65 blocks. The click box is one block, a barrier
  like the lamp's.
  - The script sweeps the tilt from -180 to 180 degrees (at pan 0 and 45). Every pose stays inside the block.
- **Three moving parts, each its own bone:**
  - `yoke` pans round the vertical axis through the turret, with no limit (it can spin).
  - `head` tilts round the axis through the arm tops, 0.66 blocks up, all the way round. The head reaches 0.30 blocks
    from that axis, so it clears the crossbar by half a texel and its top stays under 0.97 blocks.
  - `beam` rides on the head.
  - `base` doesn't move.
- **The parts:**
  - **Base:** 0.63 wide and 0.24 tall, on four feet. It has a cyan screen and four buttons on the front, grips in the
    sides and two plugs at the back.
  - **Yoke:** a chrome pan bearing, a crossbar and two arms with octagonal hubs and chrome knobs.
  - **Head:** an octagonal drum with two cooling ribs and a smaller back plate. At the front, a bezel and a lens. Tilt
    motors fill the gap between the drum and the arms.
- **The beam:**
  - It starts at the lens face, as wide as the lens (0.3 blocks).
  - It runs 6 blocks and spreads 4 degrees each side (1.2 blocks wide at the end).
  - It goes through walls and floors (the ceiling shot shows it cut off by the floor). A shorter beam for small rooms
    could be a variant in session 6.
- **Hung from a ceiling:** the same model turned half a turn. Since the head swings all the way round, every program
  works the same way up or down.

## For later sessions

- **Session 3:**
  - The beam becomes flat plates with a soft wedge texture. The blockout's ten-step saw goes away.
  - Displays: one per bone, so about 4 (base, yoke, head, beam). Session 3 measures it.
- **Session 6:** the variants to make:
  - casings: black (shown), white, chrome;
  - beam colours: white, red, green, blue, magenta, amber, plus a colour-fade program;
  - a short beam (3 blocks) for small rooms, if wanted.
- **Cubes:** 70 without the beam.
