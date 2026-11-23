# F1 racer, session 8: shipped as three rideable mounts

Made by `python tools/art/mounts/racer_ship.py`. Output: `mounts/racer/` (the BetterModel models, the Mythic pack
`Racer`, README.txt for server admins), zipped as `dist/racer-mount.zip`. Standalone like the Subawu: MythicMobs 5.13
+ BetterModel 3.5, no Occultech dependency.

| Mob | Paint job |
|---|---|
| `RACER_ECLIPSE` | Eclipse #13 (violet and gold), soft tyres |
| `RACER_SUNSET` | Sunset #21 (cream, magenta, orange), medium tyres |
| `RACER_ARCANE` | Arcane #66 (charcoal and cyan, glowing halo), hard tyres |

## Riding (as the Subawu)

- **The carrier:** a pig wearing the model. BetterModel's `mountmodel` seats the driver on the model's seat bone.
- **Getting in:** right-click anywhere on the car.
- **Controls:**
  - W drives;
  - S brakes and reverses;
  - the car turns to where the driver looks;
  - space toggles DRS while driving;
  - sneak gets out.
- **Speed:** 10.47 blocks a second (MovementSpeed 0.873), the speed the wheels' roll is made for.
- **What the skills play:** the session 7 clips by priority (park, drive with a launch, steer from the driver's
  turning, DRS, brake), the brake glow (white-hot, warm, cold), the rain light blinking, tyre squeal and smoke on
  hard turns, exhaust, and the engine (an idle hum and a high whine, all vanilla sounds).
- **Seats:** one; it's a single-seater.

## Climbing without clipping (the user's ask)

A carrier's box is square and sits in the middle of the car, so the pig steps up only when its own box meets the step.
By then the nose, 3.75 blocks ahead, would already be inside the block. So:
- **Sensors:** the model has empty `sense_*` bones: three 1.5 blocks ahead of the nose (the lead for 3 ticks at
  speed), three behind the tail, each at ground level and a block up. `@modelpart` gives their place in the world,
  turned with the car.
- **The rule:** every tick, a sensor whose ground-level block is solid and whose block above is free (a step, not a
  wall) asks for a lift.
  - **Lifting:** the `lift1` clip raises the `car` root bone (everything drawn) a block, over 2 ticks.
  - **Releasing:** it drops the tick the pig has stepped up.
  - **Ledges:** it also comes on the tick the pig starts to fall off a ledge, and holds until the tail is past it.
  - **Not solid:** grass, flowers, carpets, rails, torches, signs, crops and similar don't count, via Minecraft's own
    block tags.

Tested with a real client on server b (a driver and a spectator camera; [climb.png](climb.png),
[descend.png](descend.png)):
- **Up a one-block step:** the front wing arrives at the step face already at step height, and the car drives onto
  the step with nothing inside it.
- **Off the ledge:** the car stays level until its tail has left the ledge, then settles; the tail never goes inside
  the ledge.
- **One-tick pop:** the driver can be drawn a block high for a single tick as the pig steps up (frame 3 of
  climb.png), while the lift and the step overlap.

## Indestructible

- **Damage:** `Invincible` blocks every kind, including suffocation in walls, fire, lava, falling, explosions and
  drowning.
- **Lightning:** `PreventTransformation`, so the pig can't become a zombified piglin.
- **Pushing and handling:** `PreventKnockback` and KnockbackResistance 1; no renaming, leashing, despawning or drops.
- **Entity clearers:** the car tags itself and its hitbox entities `CLE_PROTECTED`.
- **The rider:** the pig is at Scale 1.8 (a 1.62-block box, with the model built at 1/1.8 to match), so the car can't
  enter a one-block gap and the driver's head never ends up inside a block. The pig is passive, so the cars also live
  on Peaceful servers (a magma cube would not).

## Found in testing

- **Spawning too early:** a car spawned in the first seconds after server start, before BetterModel has built its
  models, stays a plain pig. The README tells admins to spawn after startup, or kill and respawn.
- **In game:** riding, steering, the brake glow through the spokes, the tyre rings, the lettering and the mug all
  render as in the previews ([driving.png](driving.png)). No Mythic or BetterModel warnings across the runs.

## Not done

- **Walls:** two or more blocks high, they still stop the car only when the pig's own box meets them. The nose goes
  into the wall, as the Subawu's does.
- **Lift height:** the lift is one block. Stairs lift step by step.

## Fixes after the user's first ride (2026-11-21)

1. **The wheels stopped turning after space (DRS).**
   - **Cause:** BetterModel gives every bone a clip doesn't animate a rest pose at that clip's priority, unless the
     clip is set to override. So `drs_open` (priority 2) held the wheels still, and the climb's `lift1` (9) froze
     everything.
   - **Fix:** every clip now overrides, so a bone a clip doesn't animate keeps its lower clips.
   - **Measured:** the car still drives at 10.47 blocks a second with space pressed.
2. **Driving sounds without a driver.**
   - **Cause:** the launch effects played whenever the pig moved, and a player could push a parked car.
   - **Fix:** they now need someone in the driver's seat, and the car can't be pushed (`Collidable: false`).
3. **Engine and turbo instead of the cart, no drift noises.**
   - **Driving:** a high whine (a bee's buzz sped up), the combustion (a blaze burning, slowed) and a spooling turbo
     (a breeze's whirl, sped up).
   - **Removed:** the tyre squeal and the braking slide. A hard turn only puffs smoke.
   - **Braking:** gives the turbo's blow-off "pssh".
4. **Space revs the engine:** the whine climbing in four steps, then the blow-off valve. While driving it still
   toggles DRS.
5. **"Too many tags" in the console:** vanilla's `/tag` message ("already has the tag or has too many tags"). The
   cars only tag entities that don't have `CLE_PROTECTED` yet (`hastag` checks), so nothing is ever tagged twice.
   Nothing in the pack runs a console command.
6. **The view from the seat** (checked in the real client: [driver_view.png](driver_view.png)).
   - **Problem:** the first-person camera sits about 7 units lower in the seat than the riding pose predicts, so the
     dash filled the view.
   - **Fix:** the seat is 8 units higher, and the halo's hoop is lowered from 0.80 to 0.70. The hoop passes just
     under the line of sight, with the road ahead clear.
   - **Trade-off:** in third person the driver sits upright, head and shoulders above the cockpit.
   - **Rechecked:** the rider and full-lock clip checks pass at this seat and halo.

## Variable speed (2026-11-22)

The user asked for the car to speed up while driving and slow down again.

**The speed ladder:** 8 steps, 5, 6.6, 8.1, 9.7, 11.3, 12.9, 14.4 and 16 blocks a second (`RUNGS` in
racer_ship.py).
- **Speeding up:** holding W climbs a step every 4 ticks, so the top comes in 1.4 s.
- **Slowing down:** S, or half a second without W, drops back to 5 at once.
- **How it's set:** Mythic's `setspeed` sets MovementSpeed 1.0 (12 blocks a second) times the step's factor.
  BetterModel reads the attribute every tick.
- **Wheels:** each step replays `drive` at its own playback speed (speed / 10.47), so the wheels roll at every speed.
- **Climb sensors:** they reach 40 units ahead of the nose, 3 ticks at the top speed.
- **No coasting:** like every BetterModel mount, the car moves only while a key is held. Letting go of W stops it; a
  pause only makes the next push start slow.

**Measured with the real client on server b:**
- 3 s of W covered 39.6 blocks (the ladder predicts about 40; a fixed 10.5 would give 31).
- After a 1 s pause, 1 s of W covered 8.3 blocks: it started again from 5.
- S at full speed dropped the speed to the bottom, and it climbed again while W stayed held.
- No warnings in the log.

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
