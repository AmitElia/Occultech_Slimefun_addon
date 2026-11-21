# Corrupted Colossus, session 5: texture painting

## Redesign of the colouring (2026-11-21)

**The user's brief after the first painted pass:**
- The shape and silhouette are good; the colouring is not.
- No netherite and copper: vanilla iron instead.
- Redstone glowing cracks instead of the purple sculk.
- The back's machinery more complex, like a V8 engine with pistons going up and down.
- A mane around the head and neck.

| Area | Before | Now |
|---|---|---|
| **Iron** | Netherite and copper. | Vanilla golem iron: pale iron, tan shading, cool highlights. The engine and other dark parts are a cooler cast iron. |
| **The face** | Recoloured to netherite. | Vanilla's golem head and nose, pixel for pixel, at 2x. |
| **The corruption** | Purple sculk mounds and veins. | Glowing redstone cracks with dark rims in the iron: the ribs, both flanks, the hump, the right pec, the left shoulder, the left forearm, the left shin, the forehead and the left temple. They glow through `glow_cracks` (body), `glow_eyes` (head) and the limbs' glow bones. |
| **The back** | A redstone machine. | A V8 inside the torn shell. |
| **The mane** | None. | Iron shards sweeping back round the head. |
| **Lights** | Copper bulbs on the shoulders. | Redstone lamps. |

**The V8:**
- a crankcase and sump down the spine;
- two banks of four finned cylinders leaning out at 45 degrees, each with a head and a piston: an iron rod and a
  vanilla wooden piston head;
- the eight pistons as bones `piston_l0-3` and `piston_r0-3`, each sliding along its bank, at mixed strokes in the rest
  pose and racing in the overload pose;
- redstone-torch spark plugs on each cylinder;
- a glowing redstone manifold in the valley;
- exhaust headers into a pipe down each side, ending in two stacks at the hips with glowing tips;
- a flywheel with a redstone hub at the shoulders.

**The mane:**
- two layers of iron shards sweeping back at 35-55 degrees in uneven lengths: a warm dark-iron inner layer and a
  cast-iron outer layer, so the pale vanilla face stands out;
- a few shards hanging down the sides of the neck.

**Iron, self-review:**
- The first pass was blotchy, like cardboard camouflage. The iron is now calm: one-step bevels, close ramp steps,
  sparse tan mottling, and a rare rust streak.
- The mane started flat round the face, where it read as sunflower petals, and was then tilted back.
- The pistons lost their slime faces, which read as green gems.
- The flywheel is smaller.

**Cost:**
- 130 displays, up from 95: the tilted mane shards and the eight piston bones.
- For comparison, Tempest is 215.
- The value check passes and there are no half-clear texels.

**Fixes after the user's review ("incredible, much better"):**

- **The exhaust stacks clipped through the hip-end pistons.**
  - The stacks now rise from behind the engine, tilted back out of the back like a hot-rod's, each with a lip and a
    glowing tip.
  - Each side pipe turns down behind the engine into its stack, with a clamp at the bend.
  - Two plates at the hip end of the torn shell are gone, so the pipes leave through the gaps.
  - A clearance check (points sampled through every pipe against the pistons, cylinders, headers, shell plates and
    torches) finds no clashes.
- **The orange shoulder lamps read flat.**
  - The lamps (shoulders and chest) now wear vanilla's lit `redstone_lamp_on` texture at the boss's texel size.
  - The redstone-block glows (the manifold, the flywheel hub, the stack tips) wear vanilla's `redstone_block`.
- **Cost:** 131 displays.

---


## The first painted pass (superseded)

Made by `python tools/art/bosses/colossus_s5.py <client folder> [--server]`, on session 4's layout: the same islands
and the same atlas size. The `--server` run puts the painted rig on both servers.

- **Sheet:** [sheet.png](sheet.png): three-quarter, at about 10 blocks, side, a player's eye, the back, the face, the
  fist.
- **Atlas:** `occultech_corrupted_colossus_rig.png`.

## How it's painted

- **Ramps** run from a cool violet dark through each zone's colour to a warm light.
- **Form only:** the game shades by face direction, so painting adds form, plus ambient occlusion baked from the real
  geometry (creases and the undersides of overlapping parts).
- **Clusters:** detail sits in 2x2 to 3x3 clusters, never single-pixel speckle.
- **Metal:** stays smooth, with one highlight band.
- **Half-clear texels:** none. The script refuses to write an atlas with any.

| Material | What's painted |
|---|---|
| **Netherite** | A lit bevel with a groove inside it, one soft highlight band, grime pooling low, scuffed edges in broken runs, a few scratches with a shadow under them, the faint horizontal seams of vanilla's netherite block, rivets along the big plates' edges. Undersides one step darker. |
| **Copper** | Polished, with a bevel and a highlight band; the pipes ringed every six texels. **Verdigris** (green-teal oxidation) in small clusters, mostly low on the pipes and clamps and more on the dark copper. The face's brow and crest and the small parts stay clean. |
| **The machine** | Smooth-stone slabs with the channel a repeater's or comparator's signal runs in; ribbed observers; grained piston wood and a slime face with a glint; a faint grid on the cavity board under its circuit traces. |
| **The sculk** | Purple-black, with clusters of lighter violet specks; the cores darker. |
| **The glows** | Full-bright, shaded from a hot centre outward: the lamp has vanilla's lit frame, the redstone block its dots, the copper bulb a ring, the pupils hot centres. |
| **Kept from session 4** | The face (vanilla's golem head on the netherite ramp, its nose on the copper ramp) and the decals: dust, circuit, cracks, veins, tears. The dust's and tears' bright nodes are lifted a step, so they glint. |

## Self-review fix

In the first pass the verdigris was too heavy on small copper parts: the brow came out as copper and teal stripes, like
a tape measure. Verdigris now stays off the face and off parts smaller than 12 texels, and collects mostly on the pipes
and clamps.

## Not yet checked

- **In a real client:** nobody has viewed it in game yet. To look at it there:
  `/bm test occultech_corrupted_colossus_rig idle`.
- **Glow tints (session 6):** the redstone is painted red and the corruption violet. Session 6 decides whether the
  glows go neutral and are tinted per state, as on the Dread Riders, or keep their colours with the overload flaring
  the `glow_rot` bone.
