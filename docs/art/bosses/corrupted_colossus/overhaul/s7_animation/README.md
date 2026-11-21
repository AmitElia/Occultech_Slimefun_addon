# Corrupted Colossus, session 7: animation

Made by `python tools/art/bosses/colossus_s7.py <client folder> [clip ...] [--server] [--gifs] [--engine]`, after session
6. The rig with every clip is `occultech_corrupted_colossus_rig.bbmodel`, copied to both servers. Numbers:
[report.json](report.json). Lit GIFs (the real painted model, its glows tinted as the fight tints them) are in `lit/`:
one per clip, plus `engine_idle.gif` and `engine_overload.gif`, close-ups of the V8.

In game: `/bm test occultech_corrupted_colossus_rig <clip>`.

## How it moves

The motion is authored, not a few poses blended joint by joint (the craft notes from the Drowned Elder):

- **Limbs aimed in the world.** Each key pose becomes world directions for every upper and lower limb, plus the fist's
  or foot's own turn.
  - Clips blend those along the sphere at an even angular speed, so an arm raised overhead swings forward and up and
    never collapses through its middle.
  - Each frame's bone turn carries on from the last frame's, so no limb flips its roll.
- **Weight.** Anticipation before every big move (the crouch before the rear-up, the arm drawn back before the
  haymaker), an overshoot as it heaves itself up, a trembling hold at the top of the slam, and a settle after.
- **Grounded every frame.**
  - The root sets the rig down on the floor, so the knuckles and feet stay planted and the bob comes out of the gait.
  - In the slam, smash, overload and flinch the feet stay planted, and the fists may drive a quarter block into the
    ground on the impact.
- **The knuckle-walk** is a lateral sequence: left foot, left hand, right foot, right hand, a quarter apart.
  - Each limb's stance sweeps back along the floor, and its swing tucks and reaches.
  - The body rolls onto its planted side and the head counter-turns.

## The V8

**The pistons pump in every clip.** Each of the eight pistons slides along its bank with its own crank phase, in a V8
firing order (1-8-4-3-6-5-7-2), through a full 6-unit stroke (0.375 blocks, checked per clip below). The engine speed
changes with the clip:

| Clip | Engine speed |
|---|---|
| idle | 1.25 revolutions a second |
| walk | 2.5 |
| slam | revs up to almost 6 through the wind-up, stalls on the impact, picks up again |
| overload | races to 6.25 |
| spawn | still, then a splutter, then it catches |
| death | coughs and slows to a stop |

The loops turn whole cycles, so they repeat seamlessly.

## Clips

| Clip | Length | What happens |
|---|---|---|
| idle | 3.2 s loop | Breathing that heaves the hump, weight shifting fist to fist, the head looking about, the engine idling. |
| walk | 1.6 s loop | The knuckle-walk, the engine pulling. |
| slam | 2.6 s once | The 25-tick telegraph: a crouch, then it rears up with both fists locked overhead, trembling, the cracks going hot yellow and the engine screaming. Both fists drive into the ground at 1.25 s (the slam's contact). It sinks deeper, settles and stands. |
| smash | 1.2 s once | Melee: the right arm drawn back and up, a backhand haymaker across the front (contact 0.5 s), the follow-through, the recovery. |
| overload | 3.2 s once | Below 30%: a crouch, it rears up and roars, beats its chest four times, roars again and drops to its knuckles. The cracks turn orange and flicker; the engine races. |
| flinch | 0.45 s once | A hit: it jolts back, the head snaps aside. |
| spawn | 3.4 s once | The ritual arrival: slumped and dark, the engine splutters and catches, the glows come up; it pushes up, rears and roars, drops to its knuckles. |
| death | 3.4 s hold | It staggers and lists as the engine coughs. The knees give, and it pitches forward onto its face and fists (gravity, a rock back, a settle) as the last pistons stop and the glows die. |

## Checks

| Clip | Length | Largest turn between keys (degrees) | Lowest point (blocks) | Each piston's travel (blocks) |
|---|---|---|---|---|
| idle | 3.2 s loop | 0.6 (hi_head) | -0.0 | 0.375 |
| walk | 1.6 s loop | 5.4 (shin_right) | -0.0 | 0.375 |
| slam | 2.6 s once | 40.9 (forearm_left) | -0.25 | 0.375 |
| smash | 1.2 s once | 42.0 (forearm_right) | -0.13 | 0.374 |
| overload | 3.2 s once | 20.0 (forearm_left) | -0.25 | 0.375 |
| flinch | 0.45 s once | 13.6 (hi_head) | -0.0 | 0.373 |
| spawn | 3.4 s once | 15.7 (forearm_left) | -0.0 | 0.374 |
| death | 3.4 s hold | 8.7 (arm_left) | -0.0 | 0.375 |

- **The largest turns** fall on the strikes (the slam's drop, the haymaker), which are meant to be fast. No turn is a
  flip: every key is 0.025 s apart and the roll carries on from the last key.
- **The slam** goes 0.25 blocks below the floor by design: its fists drive into the ground on the impact.
- **BetterModel** built the animated rig on test server b (186 files) with no errors.

## Self-review fixes

- **The slam's arm blend.** Swinging an arm from hanging to overhead (nearly opposite directions) collapsed through the
  middle and turned one forearm 105 degrees in a single key. Directions now blend along the sphere.
- **The slam's impact.** The fists reached below the feet and lifted the body off its feet. The forearms are now angled
  forward (measured: the fists meet the floor within a unit of the feet).
- **The rises.** The rear-up and the roar started at full speed. They now ease in and overshoot.
- **The death.** It ended as a splayed crab, then as a sideways tumble with the legs in the air. It now collapses onto
  its face and fists with its knees folded under; the pose was searched for the lowest chest.
- **The walk** was timid. It has a bigger stride, more roll and more bob.

## For session 8

- **Contacts:** the slam at 1.25 s and the smash at 0.5 s.
- **Glow tints:** the tint per moment comes from session 6. The slam's tell, the overload's flicker and the fades in
  the spawn and death are previewed in the GIFs.
- **Walk speed:** check that the walk's stride matches the golem carrier's speed (0.32, and 0.4 when overloaded).
- **Layering:** whether BetterModel layers the engine's piston keys over the other clips doesn't matter, because every
  clip carries its own.
