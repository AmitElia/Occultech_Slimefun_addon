# Gallus, the Broiler (model 3), session 6: variants and readability

Made by `python bosses/broiler_s6.py [--server]` (run from `tools/art`), on top of the
[session 5](../s5_paint/README.md) painted rig, with models 1 and 2's method.

- **Sheet:** [sheet.png](sheet.png) (game shading).
- **Signs:** [signs.png](signs.png) shows each picture flat at 10x, front and back.
- **Models:** `occultech_gallus_broiler_rig.bbmodel`, plus a `_hurt` copy for review with the low-health look shown
  (ruffled, the tail plucked, the dazed sign up).

Every variant is a bone that Mythic shows or hides through BetterModel's part visibility. Nothing swaps a texture.

## The variants

| Bone | Shown | What it is |
|---|---|---|
| `rider_sign` > `sign_slap` | slap tell | A wing swatting into a red burst: get out from beside it. |
| `rider_sign` > `sign_flop` | belly-flop tell | The bird coming down (arrows) and a red shockwave on the ground: jump the ring. |
| `rider_sign` > `sign_egg` | egg-laying | An egg with a red crack: smash it before it hatches. |
| `rider_sign` > `sign_dazed` | the damage window (sat down) | Models 1 and 2's dizzy bird, kept the same on purpose: in every phase it means "hit it now". |
| `ruffle` (body), `ruffle_neck` | low health | Stray feathers splayed out of the shoulders, chest, thighs, rump, back and neck, with grey tips so they read against the white coat. |
| `loose_tail` | from the start; hidden at low health | The tail's back slab. Hiding it plucks the proud tail down to two slabs. |

**The sign boards:**
- Charcoal, red and ochre on session 5's plank (grain, seams, nail heads), laid out per face, so they read the right
  way round from in front and from behind. Each stroke has a lit top edge.
- The board now sits in front of its stick. In session 2 it was sunk into the stick, which would show through the
  picture.

**The tell pose changed.**
- **The problem:** held straight up (session 2), the sign sat behind the chicken's head, so players in front couldn't
  see it. The Rider's arm is too short to lift it upright clear of the head.
- **The fix:** `slap_tell` now has him wave it out to his left, square on to the players and tilted about 40 degrees,
  like a cartoon placard (`rider_arm_left` 84/20/40, `rider_sign` -84/0/20).
- **For session 7:** the flop and egg tells use the same hold.

**No shadow from what's gone:** the loose tail slab casts no baked shadow on its neighbour. Otherwise, once it's
plucked, the slab left behind would show a dark patch where it used to touch.

## Readability

| Condition | How it's checked | Result |
|---|---|---|
| A player's view from the front | | The sign stands clear beside the head, with the slap picture readable. |
| Night (block light about 4) | Atlas x0.3 with a cool tint. The sign stays full-bright, as on models 1 and 2. | The white bird still reads as a pale shape, and the tell stands out. |
| Hit tint | BetterModel's red (1, 0.5, 0.5). | The white body turns pink but keeps its feather detail. The legs and comb stay apart from it. |
| Low health, front and back | | The grey-tipped ruffles and the plucked tail show clearly. |

## Numbers

- **35 displays** (28 before): one each for the four sign pictures, `loose_tail`, `ruffle` and `ruffle_neck`.
- **479 cubes.**
- **Atlas:** still 1024 x 1024.
- **In BetterModel:** server b built both models at this boot with no errors (63 models). Both are in `build.zip`.
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_broiler_rig
  slap_tell`. Note that `/bm test` doesn't show hidden bones, so use the `_hurt` model to see the low-health look.

## For session 7 (animation)

- **The tell clips:** they show `rider_sign` plus one picture bone, with the new side-on hold.
- **The low-health switch:** it shows `ruffle` and `ruffle_neck` and hides `loose_tail`. A puff of feathers would
  sell the moment.
- **The flop's squash and the dazed sit:** the sign comes up while he sits on the floor.
