# Corrupted Colossus, session 6: variants and readability

Made by `python tools/art/bosses/colossus_s6.py <client folder> [--server]`, on top of session 5.
- **Sheets:** [states.png](states.png) shows every glow state: three-quarter, the engine, the face.
  [readability.png](readability.png) shows the boss at night and under the hit flash.
- **Glow bones:** [glow_bones.json](glow_bones.json).

## One model, tinted per state

**The red glows are painted neutral:** near-white, with their pattern and shading kept. In game, BetterModel's
per-bone tint colours them. They live in these bones:

| Bone | What glows |
|---|---|
| `glow_cracks` | the body's cracks |
| `glow_engine` | the V8's manifold, spark plugs, flywheel hub and stack tips |
| `glow_eyes` | the pupils, the tears, the head's cracks |
| `glow_arm_*`, `glow_fore_*`, `glow_thigh_*`, `glow_shin_left` | the limbs' dust, cracks and bracer torches |

**The redstone lamps keep vanilla's warm colours** in bones of their own (`glow_lamp_left`, `glow_lamp_right`,
`glow_lamp_chest`). The tint only dims them.

| State | Red glows | Lamps | When |
|---|---|---|---|
| calm | redstone red | as painted | walking, the smash |
| tell | hot yellow | as painted | the slam's 1.2 s wind-up (the rear-up) |
| overload | orange | as painted | below 30%: the faster slams |
| dead | a dying ember | dark | death |

**Self-review: the tell.** The first tell was white-hot, which is cream on pale iron, so the cracks disappeared at the
very moment they should flare. A hot yellow contrasts with the iron and with both the calm red and the overload
orange.

**No part swaps:** the Colossus's moments are poses (session 2) and clips (session 7).

**Fixes on the way:** the left forearm's, left shin's and left shoulder's cracks were named so they were sorted onto
the body. They now sit on their limbs, so they move with the arm and leg, and `glow_shin_left` exists.

## Readability

| Check | Result |
|---|---|
| Night (light about 4, everything but the glows at 30%) | The red cracks, the dust, the tears, the lamps and the engine draw the whole figure in the dark. The overload's orange reads just as well. |
| The red hit flash | The glows stay visible over the flash. |

## For session 8

The Mythic skills tint all the red glow bones together per state, and the lamp bones on their own. The model now
draws 133 displays: the three lamp bones were added.
