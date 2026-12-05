# Gallus, the Last Cluck (model 4), session 1: three takes

Made by `python bosses/last_cluck_s1.py` (run from `tools/art`); `python bosses/last_cluck_s1.py close` makes the
close-ups. Plan: [../../ancestor/plan.md](../../ancestor/plan.md).

The last phase (12-0%) per docs/design.md:
- A poof and a "pop", and a real-size chicken jockey bolts.
- It flutters off after every hit, runs loops and doubles back, and never leaves the arena.
- Seeds pull it close, but it chickens out near the lurer, so one player baits and the others close in.
- Caught, the Rider sulks, the chicken lays one last golden egg that holds the loot, and a single feather drifts down.

**The Rider keeps one giveaway accessory,** so the boss can be told from any chicken. That accessory is what the three
takes are mostly about.

**The sheets:**
- **[takes.png](takes.png):** one row per take, six views each:
  - side and front silhouettes, with the player (blue, 1.8 blocks) for scale;
  - a three-quarter silhouette, clay and flat colour;
  - a player's eye view from 5 blocks away, showing how small it really is in a fight.
- **The last row is the props** this model owns: the three fight eggs and three dino chick options.
- **[closeups.png](closeups.png):** the face, the Rider and a foot for each take, and each chick.

## The pick

**B's chicken, C's crown, and the shell-pants chick.** See [pick.png](pick.png) (`python bosses/last_cluck_s1.py F`
and `close F`, take F in the script).

- **The bird:** B's lean runner hen: longer shanks, the body tipped up, a stretched neck and a low streaming tail.
- **The Rider:** vanilla's baby zombie in his own clothes. His one giveaway accessory is C's gold crown, two texels
  too wide for his head and slipped down over one eye. The jockey kit (silks, cap, goggles, crop, number cloth) and
  C's cape are gone, so the crown is the only loud thing on him.
- **He sits up, reins in one hand, pointing on with the other.** B's crouch put his head right behind the chicken's,
  so from the front the two merged. Sitting up, the crown stands clear above the bird's comb.
- **The chick:** shell-pants, a fuzzy yellow chick still in the bottom of its egg, a dino tail out the back of the
  shell. It stands beside the jockey for scale.
- 178 elements together, 1.8 blocks tall to the crown's points.

## What all three share

- **Real size.** The chickens are at vanilla's own scale: 1x, one texel per vanilla pixel, with the chicken head
  exactly vanilla's. The Rider is vanilla's baby zombie at 1x. With the Rider, each take is about 1.7 blocks tall.
- **I tried 2x first and dropped it.** The 2x jockeys stood 3.7 blocks with the Rider, taller than a player and no
  longer tiny. Next to the 8-block Ancestor and the Broiler, the shrink to real size is the joke.
- **Readability comes from colour and the accessory, not size.** At 5 blocks (the last column) it's a white chicken
  with one loud thing on top, and that loud thing has to carry it.

## The takes

| Take | Size with Rider (w × l × h) | What it is |
|---|---|---|
| **A, the Spitting Image** | 0.6 × 0.8 × 1.7 | Vanilla's chicken jockey box for box: the ChickenModel and the baby zombie with his arms out. The giveaway is the Rider still wearing model 1's broken brown eggshell as a hat. The fight ends the way it began, with the eggshell he popped out with. |
| **B, the Racing Jockey** | 0.6 × 1.3 × 1.7 | "Chicken jockey" taken literally. A lean runner hen: longer shanks, the body tipped up, a stretched neck and a low, streaming tail. The Rider is a racehorse jockey in magenta and yellow silks: a quartered skull cap with a pompom, goggles pushed up, crouched forward on short stirrups, crop raised, over a white number cloth. The chase phase becomes a race. |
| **C, the Bantam** | 0.6 × 1.3 × 1.8 | A small, cocky bantam cockerel: upright, chest out, a neck cape, a tall five-point comb, long wattles, spurs, wings dropped as it struts, and an arched sickle tail. At the very end it is finally a rooster: Gallus. The Rider wears a gold crown two texels too wide for his head, slipped down over one eye, and a little red cape, pointing forward ("charge!"). |

## The props (they come with this model in the plan)

- **The fight eggs:**
  - **Splat egg:** plain white. Its yolk puddle is shown beside it.
  - **Hatch egg:** speckled, with a crack across the front and a beak poking out.
  - **Golden egg:** the loot egg, with a highlight streak.
  - All three are 10 units tall (about two-thirds of a block), big enough to hit.
- **Three dino chick options** (one is picked for the hatch eggs; they bite and run in a pack):
  1. **Raptor chick:** a bright yellow chick stretched into a raptor's lean. A long tail out behind, tiny arms, big
     feet and two teeth in the beak.
  2. **Shell-pants:** a round fuzzy chick still sitting in the bottom half of its egg. A little dino tail pokes out
     the back of the shell and clawed feet out the bottom.
  3. **Pinfeather:** a bare pink hatchling with a mohawk of pin feathers, a scaly green tail and an open, toothed
     beak. The ancestor showing through.

## My recommendation (before the pick)

**C, the Bantam**, with the **raptor chick**.
- **C has the only silhouette that isn't a plain chicken jockey.** From the side, the arched sickle tail and the tall
  comb make an outline nobody will mistake for a stray mob. Both are white and red, so they keep the white-chicken
  series look.
- **The crown is the loudest accessory at 5 blocks,** and it sets up the finish. The crowned Rider sulks, and the bird
  lays the golden egg.
- **It closes the arc on the genus name:** dinosaur, flier, broiler, and finally a rooster.
- **The raptor chick** reads as "dinosaur" at a glance even at its size, and its lean sells running in a pack.

The other two:
- **A** is the purest callback and costs the least to draw, but it is a vanilla chicken jockey with a beige cap. In
  a crowd it is the easiest to lose.
- **B** has the best gag, and the silks are bright. But the crouched jockey sits right behind the chicken's head, so
  from the front the two heads merge into one stack.

## Still rough (for session 2, whichever take)

- **Colour is flat.** Feathers, silks, gold and shell are texture work for sessions 4-5. At 1x, almost all the detail
  will be texture, so the paint carries more of this model than of models 1-3.
- **Draw cost:** 64 to 148 elements, but only a handful of displays. Session 2 counts them.
- **One pose each.** Session 2 adds the run, the flutter-off, the chickening out, the caught sulk and laying the
  golden egg.
- **The Rider's legs** pass into the bird's sides, and the reins are straight lines, as on the earlier models at this
  stage.
- **The sickle tail** (C) is three straight pieces per feather. Session 2 smooths the arch.
