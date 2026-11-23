# F1 racer, session 1 take 2: B, Active Aero, bigger

Built by `tools/art/mounts/racer_take2.py` (run from the repository root). [sheet.png](sheet.png): parked, then
driving at full steering lock with the flaps open, plus a first-person view from the rider's eye (fov 70).

Feedback on take 1: B picked; make it bigger; the rider clips through the car; the front wheels clip through the
front wing; the halo in front of the face blocks too much of the view.

What changed:
- **Bigger:** the whole car at 1.4x, now 7.2 blocks long, 2.7 wide (2.9 at full lock) and 1.5 tall. The rider stays
  vanilla size.
- **A cockpit built round the riding pose:** a vanilla player is about twice as broad as a real driver, so the opening
  is wider than his arms, his legs run under a dash cover, and the airbox stands behind the helmet, not through it.
- **Seat and halo:** the seat is raised so the eye sits 3.7 units above the halo's hoop. The hoop now crosses the
  lower part of the view, under the horizon, like an onboard camera; the road ahead stays clear.
- **Front wing moved forward**, with shorter endplates, so the front tyres clear it at full lock (25 degrees each way).

Measured (`check()` in the script, which also flags every clip in take 1's B):
- rider: 0 of 5930 surface points poke out of the body outside the cockpit opening; 0 head points inside the car
- front tyres at -25 and +25 degrees lock touch nothing

Still open for the user: the size (1.4x), and whether the helmet showing well above the cockpit reads right.
