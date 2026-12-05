# Gallus restart (2026-11-29): brief and method

The user's review of session 5: the hen's and the rooster's silhouettes and shapes are off, and the rotted rooster
"looks like a downgrade from the rest of the bosses", with boxes that don't make sense. Sessions 1 to 5 are set aside.
The fight design (docs/design.md) and the approved direction stay as they are:
- start true and move away;
- the rooster's gold-and-green colouring;
- the black rotted rooster with bone showing;
- the steel-and-plume helmet.

The model work starts again from session 1.

## What went wrong (diagnosis)

- **Curves built as stairs.** The mane was three stacked tiers and the hollow's ribs were stepped bars. A stair is the
  one thing the Blockbench style guide names as wrong for a slant or curve.
- **Boxes for the sake of detail.** Flank rows, plaques, tears and patches were each a box, so the masses read as
  crates with stickers. Detail belongs in the texture. The model carries only the big forms and the few parts that
  change the silhouette.
- **Wrong anatomy under the style.**
  - The rooster's body was a tilted crate.
  - Its legs were a thin stick under the centre with a plank for a foot, far too slight for the mass above.
  - The wing was a box with a plaque on it.
  - The tail was rigid segment chains with blunt caps, all alike.
  - The hollow added parts without a plan, so its boxes had no anatomy behind them.
- **No silhouette pass.** Forms were placed by coordinates and judged on finished renders, not iterated as
  silhouettes first.
- **Texture patterns as stripes and bricks.** Rows of lines along box edges are banding. Feathers need clusters that
  follow the form.

## Rules for this restart

From the [Blockbench Minecraft style guide](https://www.blockbench.net/wiki/guides/minecraft-style-guide), our own
[BOSS_STYLE.md](../../../../BOSS_STYLE.md), [STYLE.md](../../../../STYLE.md) and the modeling lessons kept from earlier
bosses.

1. **Silhouette first.** Every form is judged as a solid black side view, then front, then three-quarter, at full size
   and at thumbnail size, before any colour.
2. **Few, big, meaningful elements.** Shape comes from the model, detail from the texture. Every element must be a
   named anatomical part (breast, saddle, sickle, thigh) or a mechanic's part (comb tooth, binding).
3. **Slants are one rotated element; curves are a few rotated elements on bones.** Never stairs.
4. **Round masses are chamfered:** an octagonal prism, a cross of two boxes with four 45-degree plates. Not stacked
   rounded slabs.
5. **Feathers that hang or fan are planes** (one-sided elements with cut-out pixels), as Mojang does for the cold
   chicken's tail. They aren't stacked boxes. The texture gives them their pointed, ragged tips.
6. **The vanilla anchor is exact.** The chicken's face, bill and wattle are vanilla's pixels at a whole scale.
7. **Real animal proportions under the style:**
   - the rooster is an egg-shaped body tilted up at the front;
   - an S-curved neck that thickens into the hackle cape;
   - a small head;
   - legs set under the centre of mass, thick enough to carry it, with a feathered thigh, a scaled shank, a spur and
     four toes;
   - a tail that rises above the back and arcs over.
8. **One texel density** across a model, no mixels. Ramps shift in hue; clusters follow the form; no noise, banding,
   pillow or pancake shading.
9. **Every take is checked against the shipped bosses** (Dread Riders, Corrupted Colossus, Brood Mother) at the same
   camera. It must not look simpler or cruder than they do.

## References

- **Mojang's own chickens in the 26.2 client:**
  - `AdultChickenModel`: the vanilla boxes.
  - `ColdChickenModel`: one more element, a plane for a tail fin, plus a wider head ruff box.
  - The warm and cold textures: feather rows drawn as soft clusters, striped wing feathers.

  This is Mojang's answer to "a chicken with more detail".
- **Rooster anatomy:**
  - [Poultry Extension, external anatomy of chickens](https://poultry.extension.org/articles/poultry-anatomy/external-anatomy-of-chickens/)
  - [MSU labeled rooster diagram](https://www.canr.msu.edu/montcalm-county/uploads/files/Roo%20Diagram.pdf)
  - [List of poultry feathers](https://en.wikipedia.org/wiki/List_of_poultry_feathers)
  - [hackles, sickles and saddles](https://mypetchicken.com/blogs/faqs/what-are-hackles-sickles-and-saddles)

  The regions that shape the silhouette: comb, wattles, earlobe, hackles (neck cape), saddle (over the hips),
  sickles and lesser sickles (tail), the wing's bow, bar and primaries, the thigh, hock, shank, spur and toes.
- **Minecraft-style creatures:**
  - [Alex's Mobs](https://www.curseforge.com/minecraft/mc-mods/alexs-mobs): models stylistically compatible with
    vanilla's newest mobs.
  - The Blockbench wiki guide above.
  - Microsoft's [Blockbench guides](https://learn.microsoft.com/en-us/minecraft/creator/documents/blockbench): block
    out each part, then arrange; proportions decide the read.
- **Our own shipped bosses** as the quality bar: the Dread Riders' horses (vanilla head on real horse proportions),
  Corrupted Colossus and Brood Mother.

## Session 1 deliverable

For each of the three forms (the hen, the rooster, the rotted rooster), three takes:
- silhouettes (side, front, three-quarter);
- a clay three-quarter view next to a player;
- each take beside its form's other takes, so proportions are compared, not judged alone.

Then the user picks per form.
