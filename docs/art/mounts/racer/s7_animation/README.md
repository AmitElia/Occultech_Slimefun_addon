# F1 racer, session 7: animation

Made by `python tools/art/mounts/racer_s7.py [gifs]`, on session 6's three models. The models with the clips are
`racer_mount_rig_eclipse/_sunset/_arcane.bbmodel`, also on server b (`/bm test racer_mount_rig_eclipse drive`).

Lit GIFs (Eclipse; the clips are the same on all three):
- [eclipse_drive.gif](eclipse_drive.gif): a front wheel at driving speed, at 50 fps. The client smooths between ticks,
  so in game the five spokes and the brake windows are seen turning forward.
- [eclipse_steer.gif](eclipse_steer.gif): full lock left, back, full lock right, back, while rolling.
- [eclipse_drs_brake.gif](eclipse_drs_brake.gif): the flaps opening on the straight, then closing as the car brakes.
  The nose dives, the brakes go white-hot and cool to warm, and the rain light blinks at 4 Hz.
- [eclipse_launch.gif](eclipse_launch.gif): the launch squat and settle.

## Clips

None uses a BetterModel built-in name. The Mythic skills play them all with priorities: with a rider, a built-in
clip's predicate flickers and restarts it (the Subawu and Volcano Toad lesson).

| Clip | Loop | What moves | Priority |
|---|---|---|---|
| `park` | loop 0.1 s | chassis: the engine idling, a quick shiver | 0 |
| `drive` | loop 0.3 s | the four wheels (with their compound rings and brake windows) turn once; the chassis rumbles | 1 |
| `steer_left` / `steer_right` | hold, 0.2 s in | front wheels 25 degrees, steering wheel 60 | 2 |
| `drs_open` / `drs_close` | hold, 0.25 s | the three flaps flatten / close | 2 |
| `brake` | hold, 0.15 s in | the nose dives 1.2 degrees | 3 |
| `launch` | once, 0.6 s | the nose lifts 1.4 degrees, rebounds and settles | 3 |

- **Steering keeps the rumble:** the steer clips only move the knuckles and the steering wheel, so the chassis
  keeps rumbling underneath.
- **Dive and squat:** both are as deep as the floor allows. At full launch the floor clears the road by 0.05 units;
  at full dive by 0.05.

## The driving speed

The tyre is one block across, so one turn covers pi blocks. `drive` turns the wheels once every 0.3 s, so they roll
without sliding at **10.47 blocks a second**. That's 60 degrees a tick, which the client smooths. Session 8 sets the
carrier's speed to it: MovementSpeed 0.873, at 12 blocks a second per point as measured for the Subawu. A different
speed means retiming `ROLL` in the script.

## Tints (session 6), played by the skills

| What | When |
|---|---|
| rain light | on / dim alternating every 0.125 s while driving; dim when parked |
| brakes | hot while braking, warm for about a second after, then cold |
| tyre compound | set once per car (soft red, medium yellow, hard white) |

## Checks

- **On server b:** 37 of 37 models loaded with no warnings. Clips are server-side data, so the resource pack
  doesn't change.
- **Not checked headless:** BetterModel plays clips only with a player online. The motion in game (and the wheels'
  turning direction, from the same sign convention as the bosses) needs a look on a real client in session 8.
