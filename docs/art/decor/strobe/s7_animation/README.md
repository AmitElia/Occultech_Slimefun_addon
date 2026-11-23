# Strobe, session 7: the motion programs

Made by `python tools/art/decor/strobe_s7.py [install]` (from the repository root).

- **In game** (real 26.2 client on server b, night; from left: sweep, circle, figure8, scan, ballyhoo, drift,
  still):
  - [ingame_programs.gif](ingame_programs.gif): the seven programs side by side, about 11 s;
  - [ingame_programs_strip.png](ingame_programs_strip.png): six stills from it.
- **Curves:** [curves.png](curves.png): per program, where the beam points seen from above (centre = straight up, rim
  = level, front at the top, yellow to blue over the loop), and pan (orange) and tilt (blue) over one loop.
- **Numbers:** [anim_report.json](anim_report.json).
- **The shipping models:** `models/strobe.bbmodel` and `models/strobe_ceiling.bbmodel`, carrying every program as a
  clip, with `idle` = sweep.

## The programs

Each program is one looping clip. BetterModel plays one clip on a model at a time, and the block code picks which.

| Program | Loop | What it does | Tilt (degrees above the base) | Top speed |
|---|---|---|---|---|
| **sweep** (default, `idle`) | 8 s | side to side over the front in an arc, rising towards the sides | 42-64 | 41°/s |
| **circle** | 6 s | a full turn at a lean that breathes in and out: a cone of light | 50-66 | 39°/s |
| **figure8** | 10 s | a lying figure eight over the front | 46-98 | 35°/s |
| **scan** | 8 s | moves briskly between four aims, overshoots a little, settles, holds, moves on | 37-67 | 164°/s |
| **ballyhoo** | 12 s | big swings over the top, front to back: the showy one | 28-152 | 65°/s |
| **drift** | 24 s | a slow wander for a calm room | 42-120 | 27°/s |
| **still** | 2 s | straight up, for the flash programs | 90 | 0 |

- **The user's rule holds in every program.** The tilt stays within 20 to 160 degrees above the base, so the beam
  always faces away from the surface the strobe is mounted on. The hung model plays the same clips (checked in
  session 3).
- **Authored as motion, not poses.** Each program is a curve of the beam's aim over time.
  - The periods divide the loop, so every loop closes with no jump. The report checks it.
  - Scan's moves ease in, run 6% past the aim, then settle back.
  - A first scan that started at full speed peaked at 428°/s and looked twitchy. Real moving heads top out around
    250°/s.
  - A first sweep traced a figure eight like figure8, so it became an arc.
- **Keys:** every 0.1 s, linear. The worst gap between the curve and the game's in-between is 0.84 degrees (scan's
  overshoot). Everything else is under 0.1.

## For session 8 (ship)

- **Right-click cycles the program:** sweep → circle → figure8 → scan → ballyhoo → drift → still → off. Off hides the
  beam and darkens the lens (session 6).
- **Flash and colour come from the block code, not clips** (part visibility and tint, at most 3 flashes a second):
  - a strobe flash, on its own or over still;
  - the party variant's colour changes.
- **Strobes placed at different times start their clips at different times,** so a room full of them won't move in
  lockstep. All the strobes in the test row were spawned together.
- **Server b holds** the shipping pair (`strobe`, `strobe_ceiling`), the program test models (`strobe_p_*`) and the
  pack `StrobePrograms`, beside the earlier test packs.
