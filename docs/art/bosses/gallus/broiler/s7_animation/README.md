# Gallus, the Broiler (model 3), session 7: animation

Made by `python bosses/broiler_s7.py [clip ...] [--server] [--gifs | --keys]` (run from `tools/art`), on top of the
[session 6](../s6_variants/README.md) rig.

- **Sheet:** [sheet.png](sheet.png) shows every clip, six frames each.
- **GIFs:** one lit GIF per clip in [lit/](lit/), each with a player for scale. `--keys` renders 5 frames a second,
  for a quick check.
- **Model:** `occultech_gallus_broiler_rig.bbmodel`, the session 6 rig with the clips below in place of session 3's
  static poses. **Checks:** `report.json`.

## Reworked after review

The first pass was rejected as goofy, the sit-down most of all. What was wrong:

- **No weight:** the body stayed stiff while the limbs swung.
- **The sit-down:** the legs kicked straight out, and the Rider somersaulted through the air.
- **The egg squat:** it lifted one foot as if kicking.
- **The walk:** a high goose-step.
- **Transitions:** the get-up snapped upright in a frame.

Everything is now animated for weight:

- **Feet stay flat.** Each leg's foot is turned back against the whole pitch above it, so planted feet stay flat on
  the floor through crouches, leans and the sit.
- **It sits like a real chicken.** The drumsticks fold back, the shanks lie flat and it sits on its hocks, with the
  wings hanging open and the head heavy.
- **Weight leads.** Every move starts in the hips. In the slap, the wind-up loads one leg and twists the body away,
  then the swat is led by the hips. The wing follows, and the hand whips through last on a spring.
- **Gravity, not easing.** The hop and the spawn drop follow ballistic arcs. The knees give way under the sit with an
  accelerating fall, and every landing rings out through the body.
- **Follow-through from springs.** The Rider, the tail and the hands lag behind the body's real motion through damped
  springs, instead of hand-set wobbles.
- **A grounded Rider.** No pantomime: he leans with the bird, holds on, and is bounced off the saddle by the splat.
  At the sit-down he slides off the left side, lands on his seat beside the bird and puts the sign up.
- **On the floor, every frame.** After each frame is posed, the bird is set on the floor. The loose parts (the Rider
  off the saddle, the laid egg) are solved separately, so they rest on the floor and never sink into it.

## The clips

| Clip | Length | What happens | Shown |
|---|---|---|---|
| idle | 4.0 s loop | Its weight drifts from foot to foot while it breathes. Its head snaps from look to look and holds, like a chicken's. A soft cluck, a tail flick. The Rider looks around. | |
| waddle | 1.2 s loop | A heavy walk. The hock folds and the toes curl on the swing, and the knee gives as each foot lands. The body rolls over the planted foot, the head bobs once per step, and the tail and Rider follow a beat late. | |
| charge | 0.72 s loop | The same gait leaning hard forward, with longer, faster strides. | worn hat |
| flex | 2.6 s | A gathering dip, then the rise into the double-biceps with the chest filling. Two squeezes, then a crow. On release the upper wings come down first, then the hands return to the hips. The Rider pumps his fist. | |
| slap | 1.9 s | The slap sign. The weight shifts onto the left leg as the body twists away and the wing cocks back. The swat (1.0 to 1.1 s) is led by the hips, and the hand whips through last. The weight lands on the right leg. | `sign_slap` to 1.05 s |
| belly_flop | 2.8 s | The flop sign. A deep crouch with the wings swung back, then a wing-driven jump. A ballistic arc 2 blocks high pitches it over onto its belly. The splat (1.5 s) jiggles through the whole body, then a beat lying flat, and it pushes itself up. | `sign_flop` to 1.0 s |
| lay_egg | 3.0 s | The egg sign. It settles into a flat-footed squat with the tail up, then strains in three trembling pushes. The egg drops at 1.9 s and lands on the floor. A long exhale, then it stands. The Rider leans away, then looks down at the egg. | `sign_egg`, `laid_egg` from 1.9 s |
| flinch | 0.5 s | A hit: a jolt back, the head snapping aside, the knees giving a little. | |
| feathers_lost | 1.0 s | The low-health hit, then a full-body chicken shake that throws the loose feathers out. The feet stay planted. | `ruffle`, `ruffle_neck`; `loose_tail` hidden, from 0.2 s |
| winded | 2.0 s, hold | The damage window starts. A hit knocks it back a step, its knees give way, and it drops heavily onto its hocks (1.0 s). The Rider slides off the left side and puts the dazed sign up. | `sign_dazed` from 1.5 s |
| dazed | 2.4 s loop | Sat down: the head hangs and sways, the chest heaves. The Rider sits beside it with the sign up. | `sign_dazed` |
| get_up | 1.9 s | It gathers itself, rocks forward onto its wings, and heaves up one leg, then the other. Then it shakes its feathers out. The Rider jumps back into the saddle. | |
| spawn | 3.0 s | It falls 3 blocks with the wings braking and lands in a deep crouch that soaks up the fall. Then it powers up and into the flex. | |

"Shown" lists the session 6 variant bones Mythic should show during the clip (the plugin drives them, not the clip).
The worn hat (`rider_hat_worn`, with the held one hidden) is on from the attack in slap and belly_flop, and through
charge, lay_egg, winded, dazed and get_up.

## Checks (report.json)

- **Floor:** the bird stays within 0.02 blocks of the floor in every clip. The Rider and the egg never go under it.
- **Largest step per frame (1/30 s):**
  - Most clips stay under 27 degrees.
  - The largest are the slap's swat and the flop's wing-beat take-off (about 40 degrees each), the spawn landing
    (40), and the flex fist pump (37).
  - No euler flips.
- **In BetterModel:** on server b, `bm reload` loaded all 62 models, the Broiler included. Zipping was skipped because
  the pack itself didn't change (only animations did).
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_broiler_rig
  winded`. Note that `/bm test` doesn't show the hidden variant bones (signs, ruffles).

## For session 8 (ship)

- **Mythic skills:** `GALLUS_BROILER_<CLIP>`, showing and hiding the variant bones on the "Shown" timings above.
- **Hit timings:** the slap lands at about 1.05 s. The belly-flop's shockwave ring fires at 1.5 s.
- **The egg:** the laid egg stays a model bone, sat on the floor behind the bird. The fight's real egg (the one players
  smash) should spawn there at 1.9 s.
- **The flop's distance:** the bird lands 90 units (5.6 blocks) past where it jumped and slides back as it gets up. The
  hitbox should follow it, or the fight should move the carrier.
