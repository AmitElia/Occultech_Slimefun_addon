# Fog machine, session 2: the fog effect spike

The user picked take A, the stage fogger (2026-11-23). This session tries its jet in game, three ways, before the
design is locked: the fog is what the machine is for.

- **The spike:** `debug/FogSpike`, run by `/occultech fogtest <particles|sprites|bright|mix|stop> [seconds] [player]`.
  It fires a stage fogger's jet from the block the player looks at, the way they face. It's a test, not the shipped
  machine.
- **The fog sprites:** `python tools/art/decor/fog_s2.py` writes [fx/](fx/) ([puffs_sheet.png](puffs_sheet.png)):
  - two puff shapes at four strengths (alpha peak 120, 86, 56, 28), 64 x 64, with soft, noisy edges;
  - `tools/art/build_pack.py` packs each as a flat two-sided quad item model, `occultech:fog_puff_<shape><stage>`.

**In game** (real 26.2 client on server b, night; the machine is stood in by a black block, so this fog starts a
block higher than the real machine's will):

| Shot | What it shows |
|---|---|
| [ingame_modes_v1.png](ingame_modes_v1.png) | first try, left to right: particles, full-bright sprites, the mix |
| [ingame_sprites_v2.png](ingame_sprites_v2.png) | the sprites, second version, from the side, from behind (strobes in the back) and from the front |
| [ingame_with_strobes.png](ingame_with_strobes.png) | the fog beside the strobes: the hung strobe's beam runs through it unbroken |
| [ingame_jet.gif](ingame_jet.gif), [ingame_jet_strip.png](ingame_jet_strip.png) | the jet from its start, about 8 s |

## What the game showed

- **Particles read as confetti.** Cloud and white smoke are blocky, pixel-sized specks that scatter and die young;
  campfire smoke rises, which is wrong for a fog that should settle. Rejected for the cloud.
- **Fog sprites read as fog.**
  - Soft cards that always face the player, gliding out of the nozzle, growing from a third of a block to nearly
    three blocks across, and fading through the four strengths over 4.5 s.
  - They overlap into a soft, billowing cloud with no flicker.
  - The display interpolation keeps the motion smooth between the server's updates.
- **Light matters:**
  - lit only by the world, the sprites are almost invisible at night (dark grey on a dark floor);
  - full-bright, they glow like steam;
  - **chosen:** lit at least to block light 10 (sky light as it is), a lit grey-white at night and full white by
    day.
  - That minimum block light gives the fog a warm cast. Session 6 can tint the sprites (the item model's tint),
    which also gives the fog colours.
- **The first sprite version trailed like a string of balls.**
  - Every sprite followed one path.
  - **Version two** gives each sprite its own reach (0.75 to 1.25 of 3.4 blocks), spreads it sideways as it
    travels, rolls it at random, and sinks the end of the path. It spawns one every 2 ticks.
  - It now reads as a cloud that rolls out and spreads.
- **The mix isn't worth it.** Particles at the nozzle add blocky specks to a soft jet. If the nozzle needs a "spit",
  a few small white-smoke particles at most.
- **The strobes and the fog get along.** The hung strobe's beam passes through the cloud unbroken, and the floor
  strobes' beams stay visible behind it. Both are see-through, and nothing cut out the other.

## Chosen: fog sprites

## Open for the next sessions

- **Cost.**
  - The spike keeps about 45 sprites alive per machine (one every 2 ticks, 90 ticks each). It moves each one every
    5 ticks, about 9 updates a second each.
  - The shipped machine should give each sprite two or three long interpolated moves over its life (translation
    and scale in the display's transformation, eased by splitting the path), plus three texture swaps for the
    fade. That's about a sixth of the updates.
  - The machine runs bursts with pauses (session 7), so fewer sprites are alive on average.
  - Nobody gets sprites from farther than the view range.
- **Height:** the real machine's nozzle is 0.19 blocks up, a block lower than the stand-in's. The settled cloud
  should hug the floor (session 3 sets the outlet).
- **Edges up close:** single puffs show their round edges when you stand inside the cloud. Bigger, softer textures
  with more noise (session 5), or a few large, very faint sprites for the settled layer.
- **Spread and safety:**
  - the fog is cosmetic only: no blindness, no hit boxes;
  - it never leaves a fixed reach (about 4 blocks);
  - it can't be used to hide players any better than a wall of glass.
- **Sprites are never saved.** They're not persistent; a restart or a chunk unload drops them, and the machine
  starts new ones.
