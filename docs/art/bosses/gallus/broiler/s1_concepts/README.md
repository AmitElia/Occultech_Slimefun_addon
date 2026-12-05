# Gallus, the Broiler (model 3), session 1: three body plans

Made by `python bosses/broiler_s1.py` (run from `tools/art`); `python bosses/broiler_s1.py close` makes the
close-ups. Plan: [../../ancestor/plan.md](../../ancestor/plan.md).

This is the second start of this session. The first three takes (the Butterball, the Brahma, the Broad-breast) were
rejected as awful and are gone. Two things went wrong with them: they were rough blockouts of chamfered prisms, which
read as crates and stairs, and they were never checked against the approved models or in close-up.

**The sheets:**
- **[takes.png](takes.png):** one row per take, with six views: side, front and three-quarter silhouettes, then clay,
  flat colour, and a player's eye view. The blue figure is a player, 1.8 blocks tall. The last row is model 1, the
  approved Rex, at the same cameras for comparison.
- **[closeups.png](closeups.png):** the face, the Rider and a foot of each take.

## How they're built

They're built the way the approved models were (model 2's `missing_link_s2.py`), not as a blockout:
- **Shapes:** whole-texel boxes. Every big mass is one bevelled box, with each edge cut at 45 degrees, the way a
  Blockbench modeller rounds a mass. There are no stacked layers and no stair steps.
- **Rotations:** every turn is a single free angle (0, 22.5 or 45 degrees about one axis). A mass that is tilted as a
  whole sits in its own bone.
- **Real chicken anatomy:**
  - the body tipped up at the front;
  - a neck with a collar;
  - bent legs: an orange shank leaning back from the foot, then a feathered drumstick leaning forward into the body;
  - a hen's tail fanned in the body's plane, so it's broad from the side.
- **Vanilla's chicken head at exactly 6x,** as on model 1, with a modern hen's red comb.

## What all three share

- **The fight's actions:** a giant, fat farm chicken that is too heavy to fly. It flaps, hops and belly-flops into a
  shockwave, waddles into charges, slaps with its wings and lays eggs. An egg stands behind each take.
- **A new Rider, the rodeo cowboy:** vanilla's baby zombie at 3x, in a leather vest and a red bandana. He rides the
  bucking bird with one hand on the reins and waves his cowboy hat overhead ("yee-haw") with the other. I first gave
  him a lasso, but its loop read as a propeller from a distance.

## The takes

| Take | Size with Rider (w × l × h) | What it is |
|---|---|---|
| **A, the Barrel** | 7.0 × 11.2 × 10.2 | Vanilla's chicken, pumped up. A classic hen's profile, swollen: the body tipped up at the front, a deep breast, fluffy pants at the back, a short neck and collar, a hen's tail, and the wings far too small for it. |
| **B, the Fluffball** (after the silkie breed) | 7.1 × 11.2 × 11.1 | A round ball of fluff with a huge pom-pom afro on its head, a beard of fluff under the bill, and feathered feet poking out the front. |
| **C, the Strongman** | 10.8 × 9.9 × 12.4 | Chest-proud and top-heavy. A round pigeon chest thrust out, the head held high on its neck, the tail cocked up behind, the Rider in the dip between. From the front an hourglass: broad shoulders, a narrow waist and the legs in a wide A-frame, with the wings planted on its hips like fists (akimbo). The wing slap is a strongman's swat. |

The chickens themselves stand about 7-8 blocks to the top of the head. Model 1 is about 8.

## The Strongman's silhouette fix (the user's pick)

You picked C, but its silhouette looked off. The first version had three faults:
- **From the side:** the chest was one big tilted cube with the head stuck on top of it, and the low tail read as a
  third leg.
- **From the front:** it was a square block with handles, and the face was hidden behind the Rider.
- **In clay:** two crossed breast masses made faceted triangles, like a cut gem.

Rebuilt:
- **From the side, a proud S:**
  - a round breast thrust out as far as the face;
  - a neck carrying the head high above the chest;
  - the tail fanned up behind, so the back makes a dip that the Rider sits in.
- **From the front, an hourglass:**
  - broad shoulders and a round breast;
  - a narrow waist;
  - big drumsticks slanting out to wide-set feet (an A-frame stance).
- **The wings:** broad slabs out to a rounded elbow, then in to a fist on each hip, with the primaries bunched behind
  it. The elbows come in a block, so it's 10.8 blocks wide instead of 11.75.

## My recommendation

**C, the Strongman.**
- **It has the strongest silhouette of the three.** The akimbo wings read instantly from the front, and from the side
  it's a clear chest-out S.
- **Its pose is the joke:** a chicken posing like a bodybuilder because it can't fly. The wings are already out for
  the slap.
- **It's the clearest step in the arc:** model 1 is long and low, model 2 a flier. C is the first upright, top-heavy
  shape before the tiny Last Cluck.

The other two:
- **A** is the safest read as a chicken (it is the vanilla chicken, inflated), but from the front it's a plain block.
- **B's** afro is the funniest single feature, but its body is the least shaped.

## Still rough (for session 2, whichever take)

- **No colour design:** only flat part colours. Fluff, feathers and the breast are texture work for sessions 4-5.
- **One pose each.** Session 2 adds the flap-and-hop, the belly-flop, the waddle charge, the wing slap and the egg
  laying.
- **Draw cost not budgeted yet:** each bevelled box is 16 cubes. Session 2 trims the bevels that never show and
  counts displays.
- **The Rider's straddle:** his legs disappear into the bird's back, and session 2 seats them properly. The reins are
  straight lines.
