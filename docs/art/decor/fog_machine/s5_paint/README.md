# Fog machine, session 5: paint

Made by `python tools/art/decor/fog_s5.py [install]` (from the repository root), on session 4's UVs and zones,
painted in model space like the lamp and the strobe.

- **Sheet:** [sheet.png](sheet.png) shows six views in colour and grey. Atlas: [atlas_x3.png](atlas_x3.png).
- **In game** (server b at night, real 26.2 client):
  - [ingame_with_fog.png](ingame_with_fog.png): the painted fogger with session 2's fog sprites rolling low out of
    its nozzle;
  - [ingame_fog_from_nozzle.png](ingame_fog_from_nozzle.png): close up, the fog leaving the nozzle's mouth inside
    the heater ring.

## What's painted

- **Casing:** near-black, with edge highlights on the top, a darker foot row and soft shading from above.
- **Lid and front panel:** the lid has a rim, the front panel a bevel, and the socket three pins.
- **Trim and chrome:** lit from above. The feet are rubber, the handle top is bright, and the dial has a pointer.
- **Nozzle:** chrome, darkening with soot towards a black mouth.
- **Fluid window:** dense amber fluid up to a level with a light meniscus line, two bubbles, and clear glass above
  with a straight highlight streak.
  - A diagonal streak stepped on the texel grid, the lamp's lesson.
- **Heater ring:** hot yellow at its front, cooling to deep orange at the back.
- **Status LED:** green with a bright core.
- **Screen:** a fluid-level bar and status dots.

## Checked

- **Half-clear texels:** only the window's.
- **In game at night:**
  - the machine reads;
  - the heater ring and screen glow;
  - the fog leaves the front and lies low.
- **The fog leaves the nozzle.**
  - The user saw that the first in-game test fog didn't come out of the right place. It started from the block the
    tester looked at, which put it behind the machine.
  - `/occultech fogtest <mode> <seconds> at <x> <y> <z> <facing>` now starts it at the fogger's real outlet (session
    3's OUTLET, turned to the facing: `FogSpike.outlet`).
  - Session 8's block code uses the same outlet.

- **The fan spins:** [ingame_fan_spin.png](ingame_fan_spin.png) shows four frames 90 ms apart from behind, the blades
  in a different place each time. About 400 pixels of the fan change between frames, with nothing else in view
  moving.
- **In game, the model's front faces the way its carrier faces.** A carrier facing south points the nozzle south.
  Session 8's block code must turn the prop to the placement facing.

## Notes

- **Server b** holds the review model `fog_machine_paint` and the pack `FogTest`. Park them before b's build is used
  for the Occultech pack.
- The client test pack was built separately. `src/main/pack` was restored unchanged.
