# Gallus, the Missing Link (model 2), session 2: design lock

Made by `python bosses/missing_link_s2.py` (run from `tools/art`). It's take A from
[session 1](../s1_concepts/README.md), the Archaeopteryx, rebuilt as one rig: `occultech_gallus_missing_link`.

- **Design sheet:** [design.png](design.png) shows the glide (the bind pose), the front, the back with the Rider, the
  view from above, a player's view from below, clay, and the hitbox.
- **Poses:** [poses.png](poses.png) shows the ten key poses from the side, the front and in clay.
- **Numbers and bones:** [stats.json](stats.json) and [parts.md](parts.md). The Blockbench file is in `design/`.

## The shape

**Sizes:**
- 14.5 blocks wingspan and 13.9 long, beak to tail tip.
- The body is about 2 blocks wide, lean beside the Rex.
- The bind pose is the glide. The feet sit at the model's origin, so the flying entity carries it, and the body rides
  about 1.5 blocks above it.

**The head:** vanilla's chicken head at exactly 5x, with the eyes left to the vanilla texture (model 1's session 4).
A row of four little teeth hangs from the upper bill, the missing link's joke. The beak hangs open and the comb tuft
stands on the crown.

**The wings.** Each arm runs straight along x, so the wing bones are boxes square to themselves.
- **The bones:** `wing_<side>` (the shoulder), then `forearm_<side>`, then `hand_<side>`.
- **The feathers:**
  - Coverts lie over the arm from its leading edge, so from above the wing is feathers right to its front.
  - Four secondaries run straight back off the forearm.
  - Five primaries come off the hand, the outer two swept 22.5 degrees, so the tip is rounded.
  - The flight feathers are shingled a texel up and down.
- **The claws:** three clawed fingers poke out of the leading edge at the wrist, hooked down.

**The tail:** a bony tail in three bones (`tail0` to `tail2`) and a fan.
- Three pairs of feathers sweep back 22.5 degrees off every bone and overlap into a frond. My first pass set them at 45
  degrees, which read as a fishbone.
- The fan ends the tail with three feathers.

**The legs** are tucked back under the tail in flight, and let down to land and take off.

**Built for the draw cost:** every feather plane is square or turned once by 22.5 or 45 degrees, both free in
BetterModel. That's model 1's session 3 lesson, applied from the start: 207 cubes in 28 bones.

## The aviator Rider

Vanilla's baby zombie at exactly 3x, as on model 1, on a saddle over the shoulders.
- **The outfit:** a leather flying jacket and a cap with ear flaps, goggles on the forehead.
- **The scarf:** red, streaming back, on its own bone (`rider_scarf`) so it can flap in the wind.
- **The reins:** in his left hand, tied round the beak.
- **The sign:** the picture sign rides on the left arm, hidden until a tell (as on model 1).
- **The egg:** an egg on the right arm (`rider_egg`), hidden until he drops one.

**The bomb load:** a wicker basket of eggs is strapped behind the saddle.

## Poses

| Pose | What it is |
|---|---|
| glide | The bind pose: wings spread level, a slight lift at the tips. |
| flap_up, flap_down | The wing beat: the arm, forearm and hand bend in turn, so the tips trail. |
| bank | A turn: the whole bird rolled 28 degrees, the head and tail countering. |
| bomb_drop | The bombing run: a light bank, the Rider leaning out over the side to drop an egg (`rider_egg` shown). |
| swoop_tell | The tell before the swoop: it pulls up, the wings go high and back, the claws swing forward, the sign goes up. |
| swoop | The dive down the marked line: wings swept back, beak open, claws out. |
| screech | Wings flared, beak wide. The Rider covers his ears. |
| crash | The damage window: belly down on the floor, wings splayed, head knocked sideways, legs in the air, the Rider thrown clear and sitting dazed beside it. |
| takeoff | From the floor: crouched on its legs, wings raised high. |

**Placement:** the flight poses are drawn 3 blocks up in the renders, and the floor poses are set down on their
lowest point.

## The hitbox

Just the body: 2.5 blocks wide, 2.5 tall and 3.75 long. The wings, the neck, the head and the tail are left out, so a
swoop doesn't catch players with its wingtips.

## Still open (for session 3, the rig)

- **The draw cost:** counted in session 3. Some angles still come from session 1's helpers: the neck chain, the
  thighs, the crest and the scarf.
- **The sign and the egg:** the sign's pictures are session 6's work (an egg for the bombing run, the swoop). The
  egg drop is a real projectile; `rider_egg` only shows the egg in his hand.
- **The crash:** in the crash, the Rider is thrown with a position key. Session 7 animates him dusting himself off,
  shaking a fist and climbing back on.
