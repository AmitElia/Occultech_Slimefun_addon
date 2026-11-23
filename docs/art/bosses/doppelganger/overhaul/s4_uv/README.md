# Doppelganger, session 4: UV and material zones

Made by `python tools/art/bosses/doppel_s4.py --server --steve <steve.png>`. Steve comes from the 26.2 client jar and
is used only in the renders.

**Sheets:**
- [sheet_colour.png](sheet_colour.png) and [sheet_grey.png](sheet_grey.png): the moments that show each material,
  three-quarter and front.
- [atlases.png](atlases.png): the three atlases, enlarged.

**Numbers:** [uv_report.json](uv_report.json).

**Review models:** the textured `occultech_doppelganger_rig`, `_echo_rig` and `_reflection_rig` replace session 3's on
both servers. They keep the same hold clips.

**Close ups:** `colour/occultech_doppelganger_rig_reflection/` and `colour/occultech_doppelganger_reflection_rig_idle/`.

## One atlas per rig, 128 x 128

| Region | What it holds |
|---|---|
| (0, 0)-(64, 64) | **The skin layout:** the blank shells (boss) or the ink body (echo), painted in vanilla's player-skin layout. |
| (0, 64)-(64, 128) | Clear in the shipped atlas. The player-limb bones' own cubes map here, but in game those bones draw the copied skin. The renders put Steve here as a stand-in for whoever is copied. |
| (64, 0)-(128, 128) | **The props** at one texel per unit: the strings, the shards, the echo's eyes, tatters and drips. |

**The skin layout is a deliberate density exception.** Every shell and ink face uses the UV of the matching face in
BetterModel's player template. Their pixels are then exactly the copied skin's size, 16 per 15 units, the way
vanilla's hat layer sits on a player. Everything else keeps one texel per unit.

**Faces that look the same share a patch:**
- all faces of a string's lower piece, and all of its upper piece;
- both sides of a shard;
- every rim.

## The zones

| Zone | Colour | Notes |
|---|---|---|
| `blank` | grey-lilac (150, 146, 162) | The faceless mannequin. |
| `blank_face` | pale (196, 192, 204) | A smooth plate on the head's front: no eyes, no mouth. |
| `blank_seam` | dark (98, 92, 112) | A joint line at the top of each forearm and shin. |
| `ink` | (30, 24, 40) | The echo. One dark mass. `ink_hi` is a faint top light on the head and the tops of limbs, so the form reads. |
| `ink_eye` | violet (204, 120, 255), full-bright | The echo's eye slits. |
| `ink_tatter`, `drip` | darker inks | The tatters thin out raggedly toward their ends. |
| `strand` | pale violet-white, full-bright | The lower half is solid. The upper half breaks into dashes 2 texels long, with gaps growing from 1 to 10, then nothing: it fades out by spacing, not by alpha. |
| ~~`shard`~~ | removed | Was a mirror fragment, drawn by pixel-art rules. Two or three corners are broken off on clean 45-degree or 1:2 steps. It has a dark outline, a light bevel just inside the top and left, and two tones of reflected sky split by one bright 45-degree line. Silver on both sides. |

## The shell is removed (2026-11-21)

The boss no longer has a shell of shards. Two versions were tried and you rejected both:
- dithered glass, which read as noise;
- mirror fragments, which you called awful.

**The boss rig is now 30 displays**: 12 skin limbs, 12 blank shells and 6 strings.

**What the reflection and the half-health moments show now:**
- **Reflection:** a pose (arms open, still), plus what the fight already does: the white glowing outline and the
  sparks when a hit is thrown back.
- **Half health:** a flung-open pose before the reflections appear.

**A reflection** (the add each player breaks) lost its mirror fragments too, at your request: it is just your skin, 12
displays.

**Every texel is fully clear or fully opaque:** half-clear texels = 0 on all three atlases. Half-clear texels flicker
in game (the Drowned Elder's glass lesson).

## Value check

- The ink zones sit within 5 to 9 of each other: **on purpose**. The echo is one dark mass, and only its violet eyes
  and the top light break it.

## Open for session 5

- **The blank mannequin:** it gets its wood or porcelain grain and ball-joint shading.
- **The strings:** their glow and fade get checked against the night sky.
