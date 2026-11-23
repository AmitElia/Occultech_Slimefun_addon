# Fog machine, session 3: design lock and blockout

Made by `python tools/art/decor/fog_s3.py` (from the repository root). The user picked take A, the stage fogger;
session 2 chose fog sprites for its jet.

| Sheet | Shows |
|---|---|
| [design.png](design.png) | three-quarter, from behind (fan grille, socket), front, side, clay with a player |
| [rig_and_fog.png](rig_and_fog.png) | the outlet (magenta) and fan axis inside the one-block click box (yellow); the fan behind its grille; session 2's tested fog path from the real outlet, lit and at night |

The numbers are in [checks.txt](checks.txt), which the script writes and asserts.

## What's locked

- **It fits one block:** 0.62 wide, 0.63 tall with the handle, 0.87 deep. The click box is one block, a barrier
  like the lamp's and the strobe's.
- **The box** is 0.6 x 0.4 x 0.7 blocks on four feet. It has:
  - a carry handle;
  - on the front, a panel with a status LED and a small screen, and a dial;
  - vents in both sides, and a fluid window in a frame on the left side;
  - on the back, a fan grille, a power socket and a cable stub;
  - a chrome nozzle low on the front, with a heater ring round it.
- **The outlet** is where the fog leaves: the nozzle's mouth, 0.15 blocks up, 0.14 left of centre and 0.46 forward
  of the block's centre. The block code starts the sprites there.
- **The fog hugs the floor.** With session 2's sprite path from this outlet, the settled cloud's centre sits 0.26
  blocks up. The sprites are two to three blocks across by then, so the floor cuts their lower half and the cloud
  lies low at about knee height, 3 to 4 blocks out.
  - Session 2's stand-in had started the jet a block higher; this is the real height.
- **Bones** for session 4:
  - `body`: everything that doesn't move or light up.
  - `fan`: five blades on a hub behind the back grille, spinning about the front-to-back axis.
  - `glow_heater`: the ring round the nozzle. It glows as the machine warms up and while it fogs.
  - `glow_led`: the status light and the screen.
- **Facing:** the front (the nozzle) points the way the player looks when placing, so the fog blows away from them
  (four directions, like a furnace). That's for session 8's block code, not the model.
- **Built with one-axis turns only.** The strobe's session 3 found that general frames can fall into gimbal lock and
  BetterModel then misplaces the pieces. So every round part here (nozzle, heater ring, fan hub, grille) is boxes
  turned about its own axis.
- **Cubes:** 61.

## For later sessions

- **Session 4:** UVs at 48 a block (like the lamp and the strobe), zones (casing, trim, chrome, glass window,
  lights, heater), a value check.
- **Session 7:** the warm-up, burst and pause cycle:
  - the heater ring warms, the fan spins up, the LED changes;
  - the fog bursts out, then the machine pauses.
  - The sprites cut their updates to two or three long, smooth moves each.
- **Session 8:** the four facings from placement, and the sprites started at the outlet in the block's facing.
