# Doppelganger, session 3: rig and pose test

Made by `python tools/art/bosses/doppel_s3.py`; `--sheet` also renders [poses.png](poses.png). It builds on session 2's
`doppel_s2.py`. Counts are in [report.json](report.json).

**Review models (never shipped)**, copied into `run/` and `run-mythic-b/`:
- `occultech_doppelganger_rig`
- `occultech_doppelganger_echo_rig`
- `occultech_doppelganger_reflection_rig`

## The rigs

| Rig | Displays | Hold clips (`/bm test <rig> <clip>`) |
|---|---|---|
| `occultech_doppelganger_rig` | 44: 12 skin limbs, 12 blank shells, 6 strings, 14 shards | `descent`, `touchdown`, `idle`, `tell`, `strike`, `bow`, `fire`, `reflection`, `shatter`, `death` |
| `occultech_doppelganger_echo_rig` | 16 | `run`, `run2`, `strike` |
| `occultech_doppelganger_reflection_rig` | 24: 12 skin limbs, 12 glass shells | `idle` |

For comparison: the Corrupted Colossus is 133 displays and the Heartwood Horror 93.

**Hiding in the review rigs.** A hold clip can't hide a part, so every bone starts shown. A clip hides a bone by moving
it 25 blocks below the floor. The shipped model uses part visibility instead.

## Checks

- **Flicker:** 0 pairs on all three rigs.
  - Each shell is a sheath baked into the cube's size, with its own thickness (0.5 to 0.9 texels), so no two
    neighbours share a face plane. That includes the legs crosswise.
  - The knee strings sit just in front of the shells.
  - The echo's tatters sit a quarter texel off its back.
- **Long cubes:** each 88-unit string is split in two (an item model stops at 48). The longest cube is now 44.
- **Tags:** exactly the player template's (`phip`, `pw`, `pc`, `h`+`ph`, `pra`, `prfa`, `pla`, `plfa`, `prl`, `prfl`,
  `pll`, `plfl`, `pri`, `pli`, `tag`), plus `glow_`, `hi_head` on the echo, and `ob_hitbox`.
- **Built by BetterModel on server b:** all three rigs built with no errors.
  - The skin-limb bones get no item model of their own. BetterModel draws them with its `player_limb` items.

## What the player module costs

BetterModel only builds the skin-limb items (`assets/bettermodel/items/player_limb/*`) and the armor models it draws
on them when **`module.player-animation: true`** is set in its config.
- **On server b:** now on. Server `run/` still has it off.
- **Pack size:** with it on, BetterModel's build gains 5,880 files, about 1.2 MB compressed (the whole build is 3.6 MB).
- **Production:** our pack carries those assets, and BetterModel on the production server needs the module on to draw
  skin limbs. **The user confirmed on 2026-11-21 that production can turn it on.** The session 8 ship notes must state
  the setting.

## The command `/occultech skinrig [clip] [echo clip]`

- It places three rigs 3 blocks ahead of you:
  - the boss rig in **your skin and armor**;
  - the echo to its left;
  - a reflection, also in your skin, to its right.
- `skinrig clear` removes them.
- It uses `BetterModelVisuals.profiledProp`, which calls `ModelRenderer.create(location, ModelProfile.of(player))`.
  BetterModel reads the armor live from that player (`PlayerArmorImpl` reads `CraftPlayer` slots), so the copy follows
  your gear changes. Your items are never touched.

## Not yet checked: in a real client

- Whether the skin, armor and held weapon actually show on the limbs.
- To check, join server b with a pack that has b's build merged in.
