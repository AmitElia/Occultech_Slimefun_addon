# Gallus, the Ancestor (model 1), session 2: design lock

Made by `python bosses/ancestor_s2.py` (run from `tools/art`), from session 1's take A, the Rex. Plan: [../plan.md](../plan.md).
Sheets: [poses.png](poses.png) (ten key poses, side and front silhouettes and clay) and [design.png](design.png) (the
bind pose from every side, a player's eye, the hitbox, the fossil egg). Bone by bone: [parts.md](parts.md). Sizes:
[stats.json](stats.json). Rigs (flat colours): `design/occultech_gallus_ancestor.bbmodel`,
`design/occultech_gallus_fossil_egg.bbmodel`.

## Two models

| Model | Cubes | Bones | Size (blocks) | Hitbox |
|---|---|---|---|---|
| `occultech_gallus_ancestor` | 377 | 22 | 5.6 wide x 11.2 tall (to the crest; the head top is 9.3) x 15.5 long | 4.5 x 8.5 x 6.25 |
| `occultech_gallus_fossil_egg` | 44 | 2 | 4.4 wide x 5.5 tall | - (a prop) |

## What changed from session 1

- **One torso, not stacked slabs.** Each slant of the underline is now a single rotated mass: the breast tips down
  into the belly, and the rump tips up into the tail.
- **Drumstick thighs that grow out of the body's sides,** so the front view is a pear and not a column. A hem of
  feather "trousers" sits where the thigh meets the shin.
- **A rooster's tail.** The tail curves up at the end into five dark sickle feathers that arch and droop, over a
  white covert fan.
- **The eggshell hat:** half the fossil egg, cocked to one side, with a broken zigzag rim. The red crest pokes out of a
  hole in the top.
- **The Rider sits up on the shoulders,** on a pelt saddle, where he can be seen from the front.
  - His outfit: a pelt tunic with a zigzag hem and one strap.
  - His **picture sign** is a hidden bone that is shown only for a tell.
  - The reins come in two halves: one in his fist and one tied round the beak, so they don't stretch when the head
    moves.
- **Every cube is sized in whole texels** (one texel = one model unit at full size). The head stays vanilla's chicken
  at exactly 6 pixels per vanilla texel.

## Bones (pivots inside the joints)

- **`body`,** at the hips: the torso, belly and saddle. Hanging off it:
  - `neck` > `hi_head`, which carries the reins' front half. `hi_head` has two children:
    - `jaw`: the lower bill and the wattle;
    - `hat`: the eggshell, which flies off at the first big hit.
  - `arm_<side>`: the tiny arms, one bone each.
  - `tail0` > `tail1` > `tail2` > `tail_fan`: for the whip and the counterweight.
  - `rider` (the seat) > `rider_head`, `rider_arm_left` > `rider_sign` (hidden), and `rider_arm_right` (the club).
- **Legs:** `thigh_<side>` > `shin_<side>` > `foot_<side>`. They hang off the root, so the feet stay planted while the
  body rears and pecks.
- **The egg:** `shell_base` stays in the circle, and `shell_top` pops off.

## Key poses (the fight's moments)

| Pose | In the fight |
|---|---|
| idle | the stance between clips |
| walk | mid-stride, the body rolling over the planted foot |
| stomp tell | a foot raised high, the body leaning back, the Rider holding up his sign |
| stomp | the foot slammed down, the body squashed on landing (a cartoon scale key) |
| the Roar | rearing up, neck stretched, beak at its widest, the tiny arms flung out |
| jackhammer peck | body and neck pitched down, the beak at the floor (also the seed-peck) |
| tail whip | the body turned away, the tail curled through its arc |
| bonk | the Rider swinging his club down on a climber |
| hat off | the first big hit: the head knocked sideways, the hat flying |
| dazed | the phase change: slumped onto its belly, head lolling, before the feather fog |

## Decisions

- **Size:** 9.3 blocks to the top of the head, 11 to the crest's tip, and 15.5 long from the beak to the sickle
  feathers.
  - It's taller than design.md's "about 8 blocks", on purpose: it has to dwarf the flier and the Broiler that follow.
  - The legs alone are about 5.5 blocks, so players fight between and under them.
- **Hitbox: 4.5 wide, 8.5 tall, 6.25 long.** It covers the body and thighs, from the breast to the rump and up to the
  top of the back.
  - The neck, head and tail stay outside, so swinging at the tail doesn't count as hitting the body.
  - The head needs its own hit target in session 3, because players will aim at that big face.
- **Squash and stretch are scale keys on `body`.** The pose previews already use them (the stomp's squash, the roar's
  stretch). BetterModel animates scale, so the cartoon timing costs no extra geometry.

## For later sessions

- **Session 3, draw cost:**
  - Each foot is 48 cubes and each tiny arm 28, too much for their size. Merge the toes' chamfers and drop the arms'
    feather fans to one plane each.
  - Aim under 300 cubes before the in-game load test.
- **Session 3, rig:**
  - A second hitbox (or an interaction entity) for the head.
  - `glow_` isn't needed: nothing on the Ancestor glows. The fossil egg's amber may get a faint glow in session 5.
- **Session 4:** the chicken face sits at 6 pixels per vanilla texel; the eyes, nostrils and the sign's picture are
  texture.
- **Session 5 colour (open):** the white chicken plumage stays on the head, and the dinosaur parts (tail, shins) go
  earthy. The amber egg shows a curled fossil shadow through the shell.
- **Still rough:**
  - The thighs' outer faces read as flat panels in clay; texture shading should carry them.
  - The egg is a stacked blockout with no fossil inside yet.
