# Gallus, the Missing Link (model 2), session 6: variants and readability

Made by `python bosses/missing_link_s6.py [--server]` (run from `tools/art`), on top of the session 5 painted rig
(and its r1_shape revision), with model 1's method (`ancestor_s6.py`).

- **Sheet:** [sheet.png](sheet.png) (game shading).
- **Signs:** [signs.png](signs.png) shows each picture flat at 10x, front and back.
- **Models:** `occultech_gallus_missing_link_rig.bbmodel`, plus a `_hurt` copy for review with the low-health look
  shown (ruffled, feathers out, the dazed sign up).

Every variant is a bone that Mythic shows or hides through BetterModel's part visibility. Nothing swaps a texture.

## The variants

| Bone | Shown | What it is |
|---|---|---|
| `rider_sign` > `sign_swoop` | swoop tell | An arrow diving down at a red spot on the ground: get out of its line. |
| `rider_sign` > `sign_bomb` | bombing-run tell | An egg falling onto a red splash: move off the marked spot. |
| `rider_sign` > `sign_screech` | screech tell | An open beak and red sound arcs. |
| `rider_sign` > `sign_dazed` | crash landing | Model 1's dizzy bird, kept the same on purpose: in every phase it means "hit it now". |
| `loose_left`, `loose_right` | from the start; hidden at low health | Two of each forearm's four flight feathers. Hiding them opens two gaps in each wing against the sky, which is where the players look. |
| `ruffle` (body), `ruffle_neck` | low health | Stray white feathers sticking out of the sides, the belly, the back and the neck. |

**The sign boards:**
- Charcoal and a red accent on the plank, laid out per face, so they read the right way round from in front and from
  behind.
- The board now sits a texel in front of its stick. In session 2 it was sunk 0.2 into the stick, which showed through
  the picture.

## Readability

| Condition | How it's checked | Result |
|---|---|---|
| Night (block light about 4) | Atlas ×0.3 with a cool tint. The sign stays full-bright, as on model 1. | The tell still reads. |
| Hit tint | BetterModel's red (1, 0.5, 0.5). | The white body and the dark wings stay apart. |
| From straight below, day sky | | The slate wings and tail read as a clear dark shape. The low-health gaps show plainly. |
| From straight below, night sky | | Only a faint outline. This is the worst case; a lit arena does better. |

If the night outline is too faint in game, one option is to make the Rider's goggle lenses full-bright as a beacon.
That's not done yet.

## Numbers

- 42 displays (34 before):
  - each sign picture: 1
  - each loose-feather bone: 1
  - each ruffle bone: 1
- 220 cubes. No cubes over 46, so nothing split.
- Built on server b at this boot with no BetterModel errors. Both models are in `build.zip`.
