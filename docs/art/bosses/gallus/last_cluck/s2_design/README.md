# Gallus, the Last Cluck (model 4), session 2: design lock

Made by `python bosses/last_cluck_s2.py` (run from `tools/art`). It's session 1's pick
([../s1_concepts](../s1_concepts/README.md): B's runner hen, C's crown, the shell-pants chick), rebuilt as three rigs:

| Model | What it is |
|---|---|
| `occultech_gallus_last_cluck` | The boss: the runner hen and the crowned Rider. 188 cubes, 23 bones. |
| `occultech_gallus_chick` | Shell-pants, rebuilt: the dino chick that hatches from the hatch eggs. 164 cubes, 11 bones. |
| `occultech_gallus_egg` | The three fight eggs (splat, hatch, golden) as variants at one spot, plus the splat's yolk puddle. |

**The sheets:**
- **[design.png](design.png):** the bind pose, the front, the back, the Rider close up, a player's view from 5 blocks,
  the jockey beside a player, and the hitbox.
- **[poses.png](poses.png):** the nine key poses, each from the side and the front, in clay and in colour.
- **[chick_eggs.png](chick_eggs.png):** the chick's four poses (side, front, three-quarter, back) and the three eggs.
- **Numbers and bones:** [stats.json](stats.json) and [parts.md](parts.md). The Blockbench files are in `design/`.

## The jockey

**The shape is session 1's exactly.**
- **The hen:** a lean runner at vanilla's 1x. The body is tipped up, the neck stretched forward, the shanks long and
  the tail low and streaming. Vanilla's chicken head is exact, with a hen's small comb.
- **The Rider:** vanilla's baby zombie at 1x, sat up, pointing forward with his right hand. The gold crown is two
  texels too wide for his head and slipped down over his left eye.
- **Size:** 1.7 blocks to the crown's points, 0.7 wide.

**How the tilted masses are built.** The body is tipped up 22.5 degrees through its bone's rest rotation. The neck,
the head, the tail, the legs and the Rider each get the counter-turn in their own rest, so every cube stays square to
its bone and the poses add to the rest. The eye marks are thinner than a texel and are only there for the review:
session 4 paints the eyes.

**The bones:**
- `body` at the hips, with `neck` > `ck_head` > `jaw` (the lower bill and the wattle, so it can open).
- `tail` and the two `wing_<side>` bones.
- Each leg is three bones: `thigh_<side>` > `shin_<side>` > `foot_<side>`.
- **Hidden:**
  - `golden_egg`, the loot egg, shown when it lays it. It's the fight egg's size, as big as the hen, on purpose.
  - `last_feather`, the single feather that drifts down at the end (the plugin floats it).
- **The Rider:** `rider` > `rider_head` > `crown`, plus `rider_arm_<side>` and `rider_leg_<side>`. The crown has its
  own bone, so it can be knocked further askew, held on in the run, or slip off in the sulk.

**Changed from session 1:**
- **No reins.** At 1x a rein is a cube a texel thick, about as wide as the Rider's fingers, and vanilla's chicken
  jockey has none. He grips the neck feathers with his left hand instead.
- **The Rider's legs:** they hang down the bird's sides from the hips, so they no longer pass into the body.

## The poses

| Pose | What it is |
|---|---|
| idle | The bind pose: standing, the Rider pointing on. |
| run | Flat out: leaning hard forward, a long stride, the wings out for balance. The Rider leans in and holds his crown on. |
| flutter | The flutter-off after every hit: 1 block up, the wings beating over its back, the legs dangling, the beak open. |
| double_back | Doubling back: a hard banked turn on one planted leg, the head looking back over its shoulder at the players. |
| peck | Lured by seeds: pitched forward, the neck down to the floor, the tail up. The Rider leans back, bored. |
| chicken_out | Chickening out near the lurer: it rears back with the wings flared, the neck pulled in and the beak open, stepping away. The Rider stares at the lurer. |
| pop | The arrival after the "pop": standing tall, the wings out wide, the Rider's arms up ("ta-da"), the crown askew. |
| caught | Caught: it sits down like a roosting hen (the drumsticks folded, on its hocks). The Rider sits on the floor beside it, sulking with his arms crossed, his head down and turned away, the crown slipping. The last feather is in the air. |
| lay_golden | The golden egg: a squat with the tail up, the egg under it. The Rider still sulks. |

## The hitbox

0.75 wide, 1 tall and 1 long, covering the hen and the Rider's lower half. That's bigger than vanilla's chicken (0.4 ×
0.7) on purpose: this is a boss you chase and catch, not a pixel hunt.

## Shell-pants, rebuilt

You asked for more work on the chick. In session 1 it was a cube of fluff sat in a white bowl, with its feet poking out
in front and the tail hidden. Now:
- **The trousers:** the bottom half of a broken egg, raised on its legs, so its legs come out through the bottom of the
  shell like a pair of trousers. The broken rim is a ring of jagged teeth, tall and short in turn.
- **The hat:** the top half of the same egg (`shell_hat`, hidden). The chick wears it at the hatch, peeking out from
  under the rim, then loses it. The hat's teeth fill the gaps between the trousers' teeth, so the two halves close
  into the whole egg.
- **The chick:** a round fluff body and a big round head (a baby's proportions), big black eyes with a glint, a short
  beak whose lower half opens (`jaw`) with two tiny teeth, a three-feather tuft, and stubby wings held out.
- **The dino part:** a two-piece tail out through a hole in the back of the shell, with three green spines down it,
  and big clawed dino feet.
- **Size:** 1 block tall to the tuft, 0.6 wide.
- **Bones:** `hips` (the trousers) > `leg_<side>`, `tail`, `body` > `head` > `jaw`, `shell_hat`; `wing_<side>`.
- **Poses:** idle; hatch (hunkered into the trousers with the hat on); run (the pack run, leaning, wings out); bite (a
  lunge, the jaw wide open).

## The eggs

**One egg shape for everything:** 7 wide and 12 tall (three-quarters of a block). The chick's trousers and hat are its
two halves, so a hatch egg can really hold a chick.

| Variant | What it is |
|---|---|
| `splat` | Plain white. Its `yolk` bone (hidden) is the sticky puddle it leaves: 1.5 by 1.25 blocks, with shell shards. Session 8 sizes it to the slow zone. |
| `hatch` | Speckled, with a crack across the front and a beak poking through. |
| `golden` | The loot egg, gold with a highlight. The same shape as the jockey's `golden_egg`. |

## Still open (for session 3, the rig)

- **Colour is flat.** At 1x almost every detail is texture: fluff, the silk-white hen, the crown's gold, the shell's
  speckle. Sessions 4 and 5 carry more of this model than of models 1-3.
- **The draw cost:** session 3 counts the displays on the server.
- **The flutter's height** (1 block) and the run's speed come from the fight. Session 7 times them.
