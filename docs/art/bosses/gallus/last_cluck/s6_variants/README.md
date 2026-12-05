# Gallus, the Last Cluck (model 4), session 6: variants and readability

Made by `python bosses/last_cluck_s6.py [--server]` (run from `tools/art`), on top of the
[session 5](../s5_paint/README.md) painted rigs, with models 1-3's method.

- **Sheet:** [sheet.png](sheet.png) (game shading).
- **Models:**
  - `occultech_gallus_last_cluck.bbmodel`, `occultech_gallus_chick.bbmodel` and `occultech_gallus_egg.bbmodel`, with
    their atlases;
  - a `_hurt` copy of the jockey for review, with the low-health look shown.
- **Numbers:** [variants_report.json](variants_report.json).

Every variant is a bone that Mythic shows or hides through BetterModel's part visibility. Nothing swaps a texture.

## No sign this time

Models 1-3 have the Rider hold up a sign before each big attack. The Last Cluck has no attacks to warn of (it's a
chase), and session 1 set the crown as the Rider's one giveaway accessory, so he carries no sign.

## The variants

| Bone | Shown | What it is |
|---|---|---|
| `puff` | the flutter-off after every hit | Ten loose feathers in the air round the hen, grey-tipped. They sit on their own bone, so session 7 can swell it out from the body and hide it. |
| `ruffle` (body), `ruffle_neck` | low health | Stray feathers splayed out of the flanks, the hips, the back, the breast and the neck, each with a grey tip so it reads against the white. |
| `loose_tail` | from the start; hidden at low health | The tail's grey top slab. Hiding it plucks the tail down to one white slab. |
| `burst` (egg) | a splat or hatch egg smashed | Eight cream shell shards round the egg, tumbling (each on its own free turn), from the ground to the egg's top. Session 7 throws them out. |
| `gold_burst` (egg) | the loot egg cracking open | The same shards in gold. |

**The chick** gets no new bones. It dies in one hit, and its hat (`shell_hat`) is already a variant.

**Stray feathers are painted with session 5's flight-feather paint.** The end farthest from the bone's pivot is grey.
They shade nothing at rest, so showing them leaves no stray shadow. The plucked slab shades nothing either: once it's
gone, the slab left behind shows no dark patch where it used to touch.

## Readability

| Condition | How it's checked | Result |
|---|---|---|
| The flutter, mid-air | The flutter pose with `puff` shown. | The puff reads as a burst of feathers round the hen, and the crown stays clear above it. |
| Low health, front and back | | The grey tips of the strays show on the flanks, the back and the neck, and the plucked tail is visibly shorter. |
| Caught | `lay_golden` with the golden egg and the last feather shown. | The Rider sulks on the floor beside it, the gold egg sits under the tail, and the feather hangs above. |
| Night (block light about 4) | Atlas x0.3 with a cool tint, from 6 blocks. | The white hen still reads as a pale shape, with the red comb and wattle. The crown goes dull, so at night the bird is what you track. |
| Hit tint | BetterModel's red (1, 0.5, 0.5). | The hen turns pink but keeps its feather detail. The legs, comb and crown stay apart from it, even mid-flutter at low health. |
| The chick, at night and under the hit tint | | It keeps its shape and its eyes. The dark shell under it still reads. |
| The eggs | Each burst, and the hatch egg at night. | The shards read as broken shell, and the gold ones match the loot egg. At night the hatch egg's crack and speckle still show. |

## Numbers

| Rig | Displays | Session 5 | Cubes |
|---|---|---|---|
| The jockey | **26** | 22 | 196 |
| The chick | 10 | 10 | 143 |
| The eggs | **6** | 4 | 215 |

- **The jockey** gained one display each for `loose_tail`, `ruffle`, `ruffle_neck` and `puff`. Its atlas grew to
  256 × 128.
- **The eggs** gained one display each for `burst` and `gold_burst`. Each is shown only for a moment.
- **In BetterModel:** server b built all four models at this boot (with the `_hurt` copy) with no errors: 71 models
  loaded, and they're in `build.zip`.
- **Not checked yet:** nobody has seen them in a real client.
  - `/bm test` doesn't show hidden bones. Load `occultech_gallus_last_cluck_hurt` to see the low-health look.

## For session 7 (animation)

- **The flutter:** show `puff`, swell it out from the body (a scale key on the bone, as the Broiler's swell) and
  hide it as it lands.
- **The low-health switch:** show `ruffle` and `ruffle_neck`, and hide `loose_tail`.
- **The run, the double-back, the peck and the chicken-out**, and the Rider holding his crown on.
- **Caught:** the sit, the sulk, the crown slipping, and the golden egg's lay.
- **The eggs:** the hatch egg's wobble as it gets ready to hatch (a timer players can read), and the bursts thrown out.
