# Gallus, the Ancestor (model 1), session 6: variants and readability

Made by `python bosses/ancestor_s6.py [--server]` (run from `tools/art`), on top of the session 5 painted rig.
- **Sheet:** [sheet.png](sheet.png) shows every variant in the game's light, at night and under the hit tint.
- **The sign pictures:** [signs.png](signs.png) shows each picture flat at 10x, from the front and the back.
- **Review rigs:** `occultech_gallus_ancestor_rig` is the boss as it spawns. `occultech_gallus_ancestor_rig_hurt` shows
  the low-health look (cracked hat, ruffled feathers, the dazed picture up).

Mythic switches every variant with BetterModel's part visibility: there are no texture swaps and no second model.

## The Rider's sign

`rider_sign` holds the stick. It also holds five picture boards, one bone each, and all of them start hidden. A tell
shows the stick and one board.

| Bone | Picture | Tell |
|---|---|---|
| `sign_stomp` | a chicken foot over cracked ground | the stomp |
| `sign_roar` | an open beak and sound waves | the Roar |
| `sign_peck` | a beak striking down at a red X | the jackhammer peck |
| `sign_whip` | a tail under a red swoosh | the tail whip |
| `sign_dazed` | a dizzy bird with X eyes and stars | dazed: hit it now |

- **The look:** like a caveman's warning, in charcoal lines and one red accent on a calm plank, with ochre for beaks and
  stars. The lines are 2 texels thick, so they read from about 10 blocks.
- **Both sides:** each face is laid out as the viewer sees it, so the picture reads the right way round from in front
  and from behind.
- **A pose fix:** session 2's stomp tell pose laid the sign flat inside the Ancestor's head. It now holds the sign up
  beside the Rider's head, facing the players (`rider_arm_left` at -10, 0, 20).

## The damage look

- **The cracked hat:** `hat` now holds only two children:
  - `hat_whole`, the session 5 shell;
  - `hat_cracked` (hidden), the same shell with one big zigzag crack and two teeth knocked out of the rim. The crack is
    laid out in world space, so it runs on unbroken over the front, the top and the back, with a lit lip on its right.

  It's swapped in at the first warning hit. Then `hat_off` throws the `hat` bone, and Mythic hides it once it lands.
- **Ruffled feathers:** `ruffle` (on the body) and `ruffle_neck` (hidden) are stray grey feathers. They stick out of
  the sides, the rump, the breast, the belly and the neck, and they're shown at low health.
  - Every tuft sits on a free angle, so each bone costs one display.
  - Loose feathers drifting off on each hit are particles, made in session 8.

## Readability

- **At night (block light about 4):** the white plumage keeps the silhouette, but the sign would vanish. So the sign's
  bones are drawn full-bright (BetterModel brightness, block light 15) whenever they show, and a tell reads in the
  dark.
- **Under the red hit tint:** the white, orange and amber zones stay apart, and the face and the Rider still read.
- **The ambient occlusion:** it only comes from parts that are drawn together. A hidden variant shades nothing but its
  own bone, and the cracked hat is shaded as if the whole hat weren't there.

## Checks

- **Draw cost:** 88 displays, up from 80. That's the five boards, the cracked hat, and the two ruffle bones. There are
  332 cubes on the same 512 x 1024 atlas, and no half-clear texels.
- **In BetterModel:** server b built both review rigs with no errors.
- **Not checked yet:** whether part visibility on `rider_sign` also hides its children is checked in session 8. Until
  then, Mythic toggles the stick and the board bone together.

## For session 7

The animation clips: idle, walk, the five tells (each holding its picture up), stomp, the Roar, the peck, the tail whip,
the bonk, the hat crack and the hat's flight, dazed.
