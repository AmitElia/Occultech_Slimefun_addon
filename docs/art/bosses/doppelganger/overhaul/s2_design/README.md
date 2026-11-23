# Doppelganger, session 2: design lock

Made by `python tools/art/bosses/doppel_s2.py`.

**Sheets:**
- [poses.png](poses.png): the boss's ten key moments, three-quarter and front.
- [echo_reflection.png](echo_reflection.png): the echo and a reflection.

**Rigs:** [design/](design/) holds the three bind-pose `.bbmodel` files. [stats.json](stats.json) has the counts.

Take B, the Cut Strings, locked 2026-11-21.

**The skin colours are stand-ins.** In game, BetterModel draws the copied player's skin. The eyes, hair and sword in
the renders show which way it faces and are dropped on export.

## Three rigs

### `occultech_doppelganger`, the boss: 44 drawn bones

- **The body is BetterModel's player template, exactly:**
  - the bones `phip_hip` > `pw_waist` > `pc_chest` > `h_ph_head` and the arms (`pra_right_arm` > `prfa_right_forearm`, both sides);
  - the legs `prl_right_leg` > `prfl_right_foreleg`, both sides;
  - the item bones `pri_`/`pli_`, and the name tag bone `tag_name`.

  The names, pivots and cubes match `players/steve.bbmodel`. The tagged limbs draw the copied skin, with elbows and
  knees. The item bones hold the copied weapon. The name tag shows the copied player's exact name, like a real one.
- **`blank_<limb>` (12):** a grey shell over each limb, inflated half a texel. They are:
  - the faceless figure that descends;
  - hidden limb by limb from the head down on landing, as your skin develops;
  - all back again for the death.
- **`glow_strand_<head|back|wrist_r|wrist_l|knee_r|knee_l>` (6):** the strings. Each is one texel thick and 5.5
  blocks long.
  - They are root bones, which animation keeps on their limb points, running up to anchors in the sky.
  - The top dashes fade into nothing (session 5).
  - They snap and whip away on landing.
  - The right wrist's flashes back, short, for every tell.
  - All six return to haul the corpse up.
- **`shard_<0-13>` (14):** the reflection's glass shell, three rings round the body. They are hidden until the
  reflection starts, and they burst outward at half health.
- **`ob_hitbox`:** a player-sized hitbox, 0.6 x 1.9 blocks.

### `occultech_doppelganger_echo`, the dark echo: 16 bones

- **The player's proportions in ink, drawn by our own cubes.** It isn't a skin, so the echo needs no tint on skin
  limbs. Whether BetterModel can tint skin limbs at all is unproven, so the echo doesn't depend on it.
- **Details:** violet eye slits (`glow_eyes`), tatters of shadow off its back and forearms, and ink dripping from the
  fingers.
- **Afterimages** are the same model, frozen in a pose and fading out. The sheet shows a runner with three behind it.

### `occultech_doppelganger_reflection`, a reflection: 24 bones

- The owner's own skin on the player-limb bones, under a glass shell (`glass_<limb>`, 12).
- The shell gets clear glass with opaque cracks and glints in session 5, so the reflection reads as glass without any
  tint.

## The key moments

| Moment | What it shows |
|---|---|
| **Descent** | Blank and faceless, about 3 blocks up, turning slowly on six strings. Arms out with the wrists held up, one knee lifted, the head lolling. It can't be hurt. |
| **Touchdown** | The strings snap and whip upward. The skin has developed over the head, chest and upper arms; the rest is still blank. |
| **Idle** | Too still, its head cocked. |
| **The tell** | A short string flashes on its right wrist and yanks the arm up, then the blow. |
| **Strike, bow, fire** | It fights like the weapon it copied. The clips come in session 7. |
| **Reflection** | Fourteen shards lock round it. |
| **Half health** | The shell bursts. The server then spawns one reflection by each player. |
| **Death** | The skin drains back to blank, and the strings come down and haul it up by its wrists, limp. |

## For session 3 (on server b)

- **Can a model show a profile's skin on its limb bones?** The code would call
  `RenderSource.of(entity, ModelProfile.of(uuid))` from `integration/mythic`.
- **Do the limbs also show the copied armor, and do the item bones show the copied weapon?** If not, the gear is
  copied some other way.
- **Can skin limbs take a tint?** This would be nice to have; nothing depends on it.
- **The carrier:** the Mannequin holds the health today. Invisible, it would still draw worn armor, so with the model
  on, the carrier wears nothing.
