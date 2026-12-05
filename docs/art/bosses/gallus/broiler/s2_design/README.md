# Gallus, the Broiler (model 3), session 2: design lock

Made by `python bosses/broiler_s2.py` (run from `tools/art`). It's take C from [session 1](../s1_concepts/README.md),
the Strongman (with its silhouette fix), rebuilt as one rig: `occultech_gallus_broiler`.

- **Design sheet:** [design.png](design.png) shows the idle (the bind pose), the front, the back with the Rider, the
  Rider close up, a player's view, clay, and the hitbox.
- **Poses:** [poses.png](poses.png) shows the ten key poses from the side, the front and in clay.
- **Numbers and bones:** [stats.json](stats.json) and [parts.md](parts.md). The Blockbench file is in `design/`.

## The shape

The shape is session 1's exactly, now on bones:
- **From the side, a proud S:** a round pigeon chest thrust out, the head held high on its neck, the tail cocked up,
  and the Rider in the dip of the back.
- **From the front, an hourglass:** broad shoulders, a round breast, a narrow waist, and the legs in a wide A-frame,
  with the wings planted on its hips like fists.

**Sizes:** 9.5 blocks tall to the top of the comb (12.4 with the hat waved over the Rider's head), 10.7 wide at the
elbows.

**The head:** vanilla's chicken head at exactly 6x, as on model 1. The bill is split into an upper and a lower half so
it can open (the lower half and the wattle are on `jaw`). The eye marks are only there for review; session 4 paints the
eyes on the texture.

**How the tilted masses are built.** The chest, the belly, the rump, the neck, the wings and the thighs are each
tilted as a whole. Each one gets its tilt from its bone's rest rotation, so every cube inside stays square to its bone,
and the poses add to that rest rotation. The bevelled masses keep their 45-degree edges, and no cube needs a turn
BetterModel would have to draw separately.

**The wings.** Each wing is two bones:
- `wing_<side>` is the upper wing, from the shoulder to the elbow.
- `forearm_<side>` is the elbow, the lower wing and the fist on the hip, with the primary feathers bunched behind it.

So the same two bones flex, flap, slap and splay.

**The legs.** Each leg is three bones:
- `thigh_<side>` is the big drumstick, slanting out from the hip.
- `shin_<side>` is the orange shank, leaning back from the foot.
- `foot_<side>` has three forward toes and a back toe.

**The egg:** `laid_egg`, under the rump, is hidden until it lays one.

## The rodeo Rider

Vanilla's baby zombie at exactly 3x, in a leather vest and a red bandana, on a saddle on top of the shoulders.
- **The legs:** they stick straight out sideways, like a rider on a barrel. In session 1 they hung down into the
  bird's back and vanished.
- **The reins:** in his left hand. They now run to a point under the bill, then split to each side of it, instead of
  being straight lines.
- **The hat:** `rider_hat`, waved overhead in his right hand ("yee-haw"), is the bind pose. A second hat,
  `rider_hat_worn`, is hidden until he jams it on his head for the rough rides (the charge, the slap, the egg, the
  damage window).
- **The sign:** `rider_sign` on the left arm, hidden until a tell, held high above his head (as on models 1 and 2).

## Poses

| Pose | What it is |
|---|---|
| idle | The bind pose: akimbo, chest out. |
| flex | The spawn and the taunt: a double-biceps flex, the chest swelling, the beak open. |
| waddle | Mid-stride: the body rolled over the planted foot, the other foot lifted, the tail swinging. |
| charge | The waddle charge: leaning in, the head down and forward, the wings swept back, a long stride. The Rider hangs on with his hat jammed on. |
| flap_hop | The hop, 2 blocks up: wings flailing in a V, the beak open, the feet dangling, the Rider bounced off the saddle. |
| belly_flop | The shockwave: a flat splat. The body is squashed, the wings are splayed out wide, the feet kick up behind and the Rider is bounced into the air. |
| slap_tell | The wing slap tell: the body turned away and the right wing drawn back high. The Rider holds the sign up. |
| slap | The wing slap: the body twisted through, the wing swatting across the front, the beak open. |
| lay_egg | Laying an egg: squatting and straining, the rump down, the egg under it. The Rider pinches his nose. |
| winded | The damage window: sat down hard on its rump, its feet sticking out at the players. The wings hang limp, the head lolls and the beak hangs open. The Rider sits dazed on the floor by its foot. |

**Placement:**
- **The two floor poses** (belly_flop, winded) land over the spot the bird stood on, so the shockwave ring and the
  hitbox stay centred on it.
- **flap_hop** is drawn 2 blocks up.
- **The rest** stand on the floor.

**Two floor poses I tried first:**
- **The damage window on its back** with its legs in the air: lying down, this round bird reads as a ball whichever
  way it faces.
- **A belly-flop squashed the wrong way:** once it's lying down, the body's "up" is horizontal, so the squash runs
  along its back-to-front axis.

## The hitbox

The body and the legs: 6 blocks wide, 8.5 tall and 6 long. The wings, the head and the tail are left out.

## The draw cost

395 cubes in 26 bones with geometry. Only the three rein pieces sit on a turn that isn't free, so the model draws about
29 displays (model 2 draws 34). Session 3 checks this on the server.

## Still open (for session 3, the rig)

- **The egg's size:** the laid egg is about 2 blocks tall, the same as the fight's egg props. Session 6 matches them.
- **Picture signs:** session 6 makes the pictures. They're the wing slap and the belly-flop, plus the dazed sign
  shared with models 1 and 2.
- **The squash:** the belly-flop's squash is a scale key on `body`. Session 7 animates it, with the bounce back up.
