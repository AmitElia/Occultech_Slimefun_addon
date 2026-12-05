# Gallus, the Last Cluck (model 4), session 5: texture painting

Made by `python bosses/last_cluck_s5.py [--server]` (run from `tools/art`), on [session 4](../s4_uv/README.md)'s
layout: one texel per model unit, for all three rigs.

**Sheets:** all renders use game shading (`ancestor_gameview.py`: unlit, each face darkened by the way it points, as
Minecraft draws a model).
- the jockey: [cluck/sheet.png](cluck/sheet.png). Three-quarter, from about 8 blocks with a player, front, side,
  back, the hen's face, the Rider, the crown, the legs and the golden egg it lays.
- the chick: [chick/sheet.png](chick/sheet.png). Three-quarter, front, side, back and its face.
- the eggs: [egg/sheet.png](egg/sheet.png). Splat (with its puddle), hatch, golden and the puddle on its own.

**Files:**
- the atlases: `occultech_gallus_last_cluck.png`, `occultech_gallus_chick.png` and `occultech_gallus_egg.png`, each
  with a `_grey` copy;
- their models: the matching `.bbmodel` files;
- the numbers: [paint_report.json](paint_report.json).

## How it's painted

**Continuous tone, like the Broiler.** Every texel gets its own value between the material's cool shadow and its warm
light. The value is built from:
- **the material's pattern** (feathers, scutes, fluff, speckle), laid out in the bone's frame so it runs on across
  faces and across the bevel strips of a mass;
- **the form:** each bone lit from above, and occlusion baked in from the real geometry. The shells get very little
  of it, so the egg stays smooth;
- **soft mottling** over the whole coat.

**My first pass used flat steps, eight per material.** It came out like the Broiler's first paint, which you turned
down as too plain, so I switched to continuous tone before showing it.

**Vanilla's pixels stay as they are.** That's the hen's head, bill and wattle (`chicken_temperate.png`) and the
Rider's head, body, arms and legs (`zombie_baby.png`).

| Part | Painted as |
|---|---|
| **Plumage** | Staggered rows of small feathers, 4 wide and 2 tall. Each tip's middle catches the light, and the gap between two tips is in shadow. Each feather is a touch lighter or darker than its neighbours, with a faint parting between them. |
| **Cream chest** | Soft down: a scatter of lighter and darker texels, lighter on top. |
| **Wings and tail** | Flight feathers side by side, with a parting every 2 texels, lighter coverts at the root and darker tips. |
| **Legs** | Scutes down the front of the shank and across the toes, a seam every 2 texels; netted at the sides and back. |
| **Claws** | Horn, dark at the root and lighter at the tip. |
| **Comb** | Red, lighter toward the top. |
| **The crown** | A lit top edge and a darker lower edge, with chased work along the band. Inside the rim you see the Rider's own head top (vanilla's), shadowed where the band covers it. The points are lit at the tip. The jewel is at the front, with a highlight. |
| **The chick** | Butter fluff: every texel a little different, with a few lit tufts and darker dips, lighter on top. Two black eyes, each with a blue-grey glint at the top. |
| **The chick's teeth** | Two off-white texels at the front of the lower bill, seen when the jaw opens (the bite). |
| **The chick's wings, tail and tuft** | Darker feathers along their length, with darker tips. The spines are sage green, lit on top. |
| **The chick's legs** | Dino scales: a netted checker, with scutes across the toes. |
| **Shell-pants** | The hatch egg's cream shell, lightly speckled. Inside the rim it's in shadow. Each broken tooth is lit on top and darker on its inner face. The hat is the same shell, dark inside. |
| **The splat egg** | Plain cream, almost no speckle. |
| **The hatch egg** | More speckle, and a zig-zag crack round the front at the height of the beak, which pokes out through a dark hole. |
| **The golden egg** | A gold ramp lit from the top front left, with a small shine. The egg the hen lays uses the same brush. |
| **The splat's puddle** | Sticky pale egg white with a darker edge and a few shell shards. The yolk sits on it with a darker rim, and the yolk's middle has a gloss. |

## Self-review

- **Blotches:** while I was still using flat steps, the base value sat exactly on a rounding line, so faint noise
  flipped whole texels and the shells came out patchy. Continuous tone fixed it.
- **The crown:** the band's top face first drew as a solid brown lid over his head. It now shows his head top inside
  a lit rim.
- **The hatch crack:** the first crack was a thick black belt. It's now a thin zig-zag in a mid brown-grey, with a
  small hole round the beak.
- **The golden egg's shine:** it first covered a quarter of the egg and read as a missing piece. It's now a few texels.
- **The chick's fluff:** cellular clumps read as dirt. It's now finer, with sparse light tufts.

## Checks

| Rig | Cubes | Displays | Colours in the atlas |
|---|---|---|---|
| The jockey | 177 | 22 | 794 |
| The chick | 143 | 10 | 577 |
| The eggs | 199 | 4 | 530 |

- **No half-clear texels.**
- **In BetterModel:** server b built all three painted models with no errors: 70 models loaded, and the new textures
  are in that boot's `build.zip`.
- **Not checked yet:** nobody has seen them in a real client. To try them:
  - `/bm test occultech_gallus_last_cluck run`
  - `/bm test occultech_gallus_chick bite`

## For session 6 (variants)

- **The damage look:** a ruffled hen with feathers missing, and the crown knocked further askew.
- **Readability:** at night and under the hit tint. The white hen must not blow out under the red tint.
- **The eggs:** a cracked splat for the moment it bursts, and the hatch egg's crack opening wider.
