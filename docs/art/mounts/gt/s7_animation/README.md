# GT convertible, session 7: animation

Made by `python tools/art/mounts/gt_s7.py [gifs]`, on session 6's three models. The models with the clips are
`gt_mount_rig_green/_black/_grey.bbmodel`, also on server b.

**Lit GIFs** (green; the clips are the same on all three):
- [green_drive.gif](green_drive.gif): a front wheel at driving speed, 50 fps.
- [green_steer.gif](green_steer.gif): full lock left, back, full lock right, back, while rolling.
- [green_brake.gif](green_brake.gif): rolling, then braking: the nose dives and the brake lights come on.
- [green_launch.gif](green_launch.gif): the launch squat, rebound and settle.

The offline renders draw two of each rim's four bars black. In game all four show (session 5).

## Clips

None uses a BetterModel built-in name. Session 8's Mythic skills play them all with priorities: with a rider, a
built-in clip's predicate flickers and restarts it (the Subawu, Volcano Toad and racer lesson). Every clip is
`override`.

| Clip | Loop | What moves | Priority |
|---|---|---|---|
| `park` | loop 0.12 s | chassis: the V8 idling, a slower, deeper shiver than the racer's | 0 |
| `drive` | loop 0.3 s | the four wheels turn once; the chassis rumbles | 1 |
| `steer_left` / `steer_right` | hold, 0.2 s in | front wheels 25 degrees, steering wheel 90 | 2 |
| `brake` | hold, 0.15 s in | the nose dives 1 degree and drops 0.1 units | 3 |
| `launch` | once, 0.7 s | the nose lifts 1.2 degrees, rebounds 0.3 and settles | 3 |

- **Steering keeps the rumble:** the steer clips move only the knuckles and the steering wheel.
- **Body roll:** the session 2 poses had a 1.5 degree roll in corners. It would take the chassis away from the
  rumble, so it's left out, as on the racer.
- **Dive and squat:** both stay within the poses checked in session 2 (lowest point +1.6 units).

## The driving speed

The tyre is 0.98 blocks across, so one turn covers 3.08 blocks. `drive` turns the wheels once every 0.3 s: they roll
without sliding at **10.3 blocks a second**. Session 8's speed ladder sets the clip's speed per rung (BetterModel's
state speed, `sp=`), as the racer's does.

## Tints (session 6), played by the skills

| What | When |
|---|---|
| brake lights (`glow_tail`) | full with the `brake` clip, (140, 140, 140) otherwise |

## In game (server b, 2026-11-22)

Clips are server-side data, so the resource pack doesn't change. Three review mobs (`GT_ANIM_DRIVE`, `_STEER`,
`_BRAKE` in the `GtReview` pack) play the clips with Mythic's `state{}`. [ingame.png](ingame.png):
- **Top:** `steer_left` on the black car: its front wheel is turned out of the arch.
- **Bottom:** `drive` on the green car, three frames 60 ms apart: the spokes are in a different place each time.

The brake clip and tint ran without errors. Its look is checked in the GIF, not in the client.
