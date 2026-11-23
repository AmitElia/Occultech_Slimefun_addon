# GT convertible, session 8: the rideable car

Made by `python tools/art/mounts/gt_ship.py`. It writes `mounts/gt/` (the files as they land in `plugins/`) and the zip
`dist/gt-mount.zip`. MythicMobs 5.13 + BetterModel 3.5, nothing else. Install notes: `mounts/gt/README.txt`.

**Cars:** `GT_GREEN`, `GT_BLACK`, `GT_GREY` (`/mm mobs spawn GT_GREEN`).

## What it is

- **The carrier:** a pig at Scale 1.8 wearing `gt_mount_<paint job>`.
  - Its box is 1.62 blocks, so it can't drive under a one-block gap and no rider's head ends up in a block.
  - It is invincible: no damage, no suffocation, never despawns, can't be pushed, knocked back, renamed, leashed or
    turned by lightning.
  - The model is baked at 1/1.8, because BetterModel draws it times the carrier's scale.
- **Four seats:**
  - The first right-click takes the driver's seat (front left). The next ones take the front passenger's seat, then the
    back row.
  - The pack counts riders itself, as the Subawu does (players carry `gt_rides` / `gt_seat`; the car keeps
    `gt_takenN`).
  - When the driver gets out the passengers do too.
- **Driving:**
  - W drives, S brakes and reverses, the car turns to where the driver looks, space revs.
  - The speed ladder climbs a rung every 5 ticks of W: 4.5, 6, 7.5, 9, 10.5, 12, 13.5, 15 blocks a second. It drops to
    the bottom on S, or after half a second without W.
  - Each rung replays `drive` at its own speed, so the wheels roll without sliding.
- **Clips (session 7), played with priorities:**
  - `park` with no driver; `drive` while moving, with `launch` on pulling away;
  - `steer_left` / `steer_right` from the driver's turning, `brake` on S;
  - `lift1` raises the whole car a block before a step.
- **Lights:**
  - With a driver, the headlights' brows go full and the taillights go to running (8C8C8C).
  - Braking turns the brake lights full (FFFFFF).
  - Without a driver, both dim (50/40).
- **Climbing:** the racer's sensors (ahead of the nose with a 40-unit lead, behind the tail, at ground level and a
  block up) ask for the lift. The car rises before any part reaches the step and settles once the pig has stepped up.
- **Sounds** (vanilla, only with a driver):
  - a V8 burble when parked;
  - the note higher, with the turbos spooling, while driving;
  - a rev with a blow-off on space and when pulling away;
  - a door and a starter when the driver gets in.
- **Silent console:** no `command{}` anywhere. The `CLE_PROTECTED` tagging is Mythic's own `addtag`, guarded by
  `hastag`.

## Checked in game (server b, 2026-11-22, two real clients)

- **Loads clean:** 3 mobs; no Mythic or BetterModel errors; 3 models in the pack.
- **Seats** ([seats.png](seats.png)): the driver sits front left with a clear view over the dash and hood. The second
  player is seated front right, beside the driver.
- **Speed:** 3 s of W took the car from z 20 to 54.5: 34.5 blocks, as the ladder predicts (about 35).
- **The passenger rides along** ([after_driving.png](after_driving.png)).
- **A one-block step** ([climb.png](climb.png)): the car rose before the step and drove up onto it (y -60 to -59),
  with nothing in the step.
- **Getting out** ([passenger_out.png](passenger_out.png)): the driver sneaked out and the passenger was put out too,
  standing beside the car.
- **The console:** the only lines in the whole run were the test's own commands.

**Not checked in game:**
- the brake lights' tint while braking (session 6 checked it in renders);
- the sounds;
- the back-row seats (only two clients were run).

## Known limits

- **Windscreen height:** the windscreen's top is 2.08 blocks up, a little over the box. Under a ceiling exactly two
  blocks up it touches the ceiling block.
- **Cost:** each car is 179 displays (the racer is 52); that's the smooth body.

## Fix 2026-11-22: floating after snow, slabs or soul sand; pickup as a spawn egg

The user: "sometimes when driving over half blocks, snow or soul sand the car stays floating a block above the ground
forever", and the cars should be picked up like the Orrery. The same fixes are in the F1 racer (racer_ship.py) and the
GT (gt_ship.py).

- **The cause (BetterModel):** only `lift1` moves the `car` bone. When the lift is removed while no other clip is
  moving that bone (the car had just stopped while lifted: at a step's edge, on snow, entering soul sand), BetterModel
  counts the bone as back at rest but never sends it there, so the car stays a block up. Driving on brought it down
  only because the drive clip resent the bone. The skills' own state was right all along (a debug print showed
  lift=0 while the car floated).
- **The fix:** a `ground` clip holds the `car` bone at road level, priority 8 under the lift's 9.
  - It's played on spawn, on load, every minute and whenever the lift is removed.
  - It holds the bone 0.1 units up, not at 0: a clip at exactly rest also sends nothing.
- **Fewer false lifts:**
  - The ground-level sensor sits 0.9 of a block up, not 0.5, so a thin layer or a half block is no longer read as a
    step.
  - Snow layers are passable.
  - A parked car never asks for a lift.
  - A lift that hasn't carried the car up within 40 ticks drops and rests 20 ticks.
- **Pickup:** sneak + right-click on an empty car gives the player its spawn egg and removes the car. Anyone can, but
  not while someone sits in it. Placing the egg spawns the car again.
  - It's `mm eggs give`, so Mythic prints one line per pickup ("Gave 1 Mythic Eggs to <player>"). Driving stays
    silent.
- **Checked on server b with real clients:**
  - Both cars driven over snow layers, a slab row and soul sand, stopping on each.
  - Watched from the side, both rest on the surface at every stop. Before the fix both floated a block up on snow and
    soul sand.
  - Sneak + right-click gave a GT Green egg and a Sunset egg; the GT egg placed the car back.

## Showcase GIF (2026-11-22)

[gt_showcase.gif](gt_showcase.gif) (still: [gt_showcase_still.png](gt_showcase_still.png)), made by
`python tools/art/mounts/gt_showcase.py`: 14 s at 12 fps, 640 x 360, in the bosses' showcase studio. The reel:
1. **Reveal:** the three parked in a fan, lights on, the camera dollying in on the green one.
2. **Green:** a low front tracking shot as it drives at the camera.
3. **Matte black:** a low side tracking shot as it overtakes the camera.
4. **Grey:** carving a circle with its front wheels turned, the camera chasing outside it.
5. **Finale:** the three in formation driving at the camera as it cranes up over them.

The shipped painted models, wheels rolling for the distance driven, front wheels steering. One Blender run builds the
stage and renders every frame (`gt_showcase_blender.py`, about 4 minutes).

**Wheel fix found while making it:**
- **The fault:** the flicker pass had pushed some tyre bars up to 0.8 units sideways, past the rim, so on some wheels
  they covered the rim's diagonal spokes (dark wedges). That was in game too, not only in the offline renders.
- **The fix:** `gt_s4.centre_wheels` puts every wheel's parts back on the axle in layers:
  - the tyre bars 0.06 apart;
  - the rim bars and hub bars 0.07 apart, outside them.
- **Result:** flicker pairs 0. Sessions 6 and 7, the pack and `dist/gt-mount.zip` are rebuilt with it.
