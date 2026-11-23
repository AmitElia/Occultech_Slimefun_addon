# Doppelganger, session 6: variants and readability

Made by `python tools/art/bosses/doppel_s6.py --server --steve <steve.png>`, on top of session 5's painters.

**Sheets:**
- [states.png](states.png): the glow states and the afterimage trail;
- [readability.png](readability.png): at night and under the hit flash.

**Review models**, on both servers:
- `occultech_doppelganger_rig`
- `occultech_doppelganger_echo_rig`
- new: `occultech_doppelganger_echo_ghost_rig`

## Glow states

The glows are painted neutral and coloured per state with BetterModel's per-bone tint. One model then serves every
moment.

| Bones | State | Tint | When |
|---|---|---|---|
| `glow_strand_*` | calm | violet-white | the descent |
| | tell | warm white, hotter | the wrist's yank before a blow |
| | dying | deep violet | the strings hauling the corpse up |
| echo `glow_eyes` | hunting | violet | the run |
| | strike | pink-white flare | the blow as it passes you |

## The afterimages: a ghost model

A tint only darkens, so it can't fade black ink into the air.

**`occultech_doppelganger_echo_ghost`** is the echo's rig painted in pale violet "ghost ink", with a paler rim.
- Each afterimage is a ghost frozen in the pose the echo had there.
- The whole model's tint steps down from fresh (255, 255, 255) to fading (176, 168, 206) to faint (104, 98, 132).
- Then it sinks into the floor and is removed.
- **The trail reads:** the black echo first, then ghosts fading the further back they are.

## Readability

- **The echo at night:** unlit, only its eyes show. So the echo and its afterimages are drawn **full-bright**
  (BetterModel's brightness, block light 15). The ink stays black, and the violet rim and drips stay legible in the
  dark.
- **The descent at night:** the porcelain sinks into the dark. It is held at **block light 12**, as if lit by its own
  strings.
- **The hit flash:** BetterModel's red damage tint reads clearly on the porcelain and the strings.
  - **On the copied skin it is unproven:** it depends on whether BetterModel tints skin limbs, which session 8 checks.
  - The fight already shows hits with particles and the reflection window's white glow.

No part swaps: the moments are poses (session 2) and clips (session 7).
