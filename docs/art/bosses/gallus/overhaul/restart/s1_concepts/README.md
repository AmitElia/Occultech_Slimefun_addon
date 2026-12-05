# Gallus restart, session 1: concepts

Made by `python tools/art/bosses/gallus_r1.py`, to the rules in [../design_brief.md](../design_brief.md). That file
also covers the research, the diagnosis of the first attempt and the method.

**Sheets, one per form:** [hen.png](hen.png), [rooster.png](rooster.png), [rotted.png](rotted.png). Each row is a take,
shown five ways:
1. side silhouette;
2. side in flat colour;
3. front silhouette;
4. three-quarter silhouette;
5. three-quarter in flat colour, with a player for scale.

These are shape concepts: flat colours on the real elements. Texture comes later.

## What's different from the first attempt

- **Silhouettes came first, iterated before any colour.** That pass caught three problems in this session alone:
  - heron-long legs;
  - a cape that didn't read;
  - a tail that splayed like rake tines.
- **Round masses are chamfered prisms** (two crossed boxes and four 45-degree plates) shaped into eggs with tapered
  caps. Nothing is stacked into tiers.
- **Every slant is one rotated element.** The neck is an S of two masses. Each sickle is a smooth arc of plane
  segments, the inner ones highest and longest.
- **Hanging and fanning feathers are tapered planes:** the hackle cape (two rings), the saddle, the tail fan, the
  sickles and lesser sickles, the primaries. Session 4 cuts their pointed tips into the texture, as Mojang does for
  the cold chicken's tail.
- **Real rooster anatomy** (see the brief's references):
  - an egg body tilted up at the front;
  - legs about a third of the height, thick enough to carry it, set under the centre of mass, with a feathered
    thigh, a scaled shank, a spur, three toes and a back toe;
  - a small head with a hooked beak, wattles and earlobes;
  - a single comb whose three broad points are the countdown's teeth.

## The hen (phase 1)

| Take | What it is |
|---|---|
| **A, refined vanilla** (67 elements) | Vanilla's boxes at 5x, face exact. Additions: Mojang's own cold-chicken pieces (a head ruff, the tail fin made into a three-feather tuft), chamfer plates on the body's long edges, layered primaries, and legs thick enough to carry it, with a hock, three toes and a back toe. |
| **B, vanilla head, hen body** (179) | Vanilla's head at 4x, face exact, on a plump egg-shaped hen. A feather ruff, folded wings with primaries, a small upright tail fan, thick legs. |
| **C, heavy vanilla** (69) | A, deeper in the chest, with heavier legs and feet and a ruff cape. |

## The rooster (phase 2): one builder, three carriages

| Take | What it is |
|---|---|
| **A, proud** (230) | The classic silhouette: tilted 28 degrees, a full fountain tail high over the back, a flared cape. Reads as "rooster" at once in every view. |
| **B, gamecock** (218) | Upright (42 degrees), long thick legs, a tight short tail, a bigger cape: the fighter. |
| **C, heavy** (242) | Broad and low, a huge cape, a long sweeping tail: the most mass and boss presence. |

## The rotted rooster (phase 3): the same builder with decay, gliding with its wings spread

| Take | What it is |
|---|---|
| **A, ragged** (259) | The rooster's own silhouette, black. The right flank is rotted open: ribs arc over a dark cavity with the violet fire inside. The left wing is stripped to its bones with two feathers left, and the right wing is missing feathers. A sickle and two saddle feathers are gone. |
| **B, half-skeleton** (296) | Split down the middle. The right side is bone: open ribs, the wing's bones, a bare femur and shank, half the skull. The neck is bare vertebrae with a strip of mane on the left. The left side is still feathered. |
| **C, carrion** (265) | A hunched, level carriage. The neck is bare vertebrae, low and forward; the skull is bare; the ragged wings are spread wide; the tail droops. |

## My recommendations

- **Hen:** **A**. It is the vanilla chicken at a glance, which is what "start true" needs, and its additions are
  Mojang's own kind of detail. B is the pick if you want the body to read as a real hen; its head is still
  vanilla's.
- **Rooster:** **A**. Its silhouette is the most iconic. **C** is a strong alternative if you want more mass and
  presence for the final boss.
- **Rotted:** **B**. The split reads instantly: what it was on one side, what it has become on the other. It's built
  on the same body as the rooster, so it stays at the rooster's quality. A is the subtler version. **C is the
  weakest:** its level body reads as a long barrel.

## Not done yet

- **Textures:** none yet. The flat colours only separate materials.
- **Planes:** they are drawn here with a little thickness so they render. In the shipped model they become true
  planes.
- **Rigging:** the concepts use free rotations. Session 2 turns each chosen take into bones, an angle per bone.
- **The Rider:** he sits on the hen at the saddle as before. His helmet is take A's steel with the red plume, as
  approved.
