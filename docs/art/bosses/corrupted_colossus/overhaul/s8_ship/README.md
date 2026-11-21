# Corrupted Colossus, the Wired Brute: session 8 (ship)

Script: `python tools/art/bosses/colossus_ship.py`, run after `colossus_s7.py`. Lit previews of every clip, plus the V8
close up: [../s7_animation/lit/](../s7_animation/lit/).

**Showcase:** [colossus_showcase.gif](colossus_showcase.gif) shows the fight in one take from one camera, made by
`tools/art/bosses/colossus_showcase.py`:
- the spawn and roar;
- the idle, the knuckle-walk and the haymaker;
- the slam;
- the overload, with its walk in orange;
- the collapse.

## What shipped

**`src/main/models/occultech_corrupted_colossus.bbmodel`:** the final rig.
- It holds the session 7 clips (idle, walk, slam, smash, overload, flinch, spawn, death), with the V8's eight pistons
  pumping in every one, and the session 6 neutral redstone glows: 551 elements, one hitbox, 133 displays.
- **The limb glow bones were renamed `glow_wire_<limb>_<side>`.** BetterModel drops the `glow_` tag from a bone's
  name, so `glow_arm_left` would have collided with the arm bone `arm_left`.
- **The ship script refuses** such a collision, flickering faces, half-clear texels, and a tinted bone that's missing.

**`src/main/mythic/Mobs/CorruptedColossus.yml`, `Skills/CorruptedColossus.yml`:** look and sound only.

| Skill | What it does |
|---|---|
| `CORRUPTED_COLOSSUS_STATE_CALM` / `_TELL` / `_OVERLOAD` | Tint the ten red glow bones. Each tint is applied twice, 12 ticks apart, so a hit flash can't undo it. |
| `SLAM` | The rear-up and the tell, with pistons hissing. |
| `SMASH` | The haymaker. |
| `OVERLOAD` | The roar and the chest beats (anvil thuds), turning the cracks orange. |
| `FLINCH` | A hit. |
| `DEATH` | Every glow dark, the lamps included. |

**`boss/tier3/CorruptedColossusRig.java` (generated):** where the model's parts are, in blocks from the carrier's feet.
- Both fists at the slam's contact: 4.3 ahead.
- The right fist at the haymaker's contact: 2.5 ahead, 2 up.
- The engine: 1.3 behind, 4 up.

**`MythicPackInstaller`:** both Mythic files and the model are on its fixed lists.

## The fight (`CorruptedColossus.java`)

Without MythicMobs and BetterModel nothing changes: a 1.8x iron golem with vanilla melee. With the model:

- **Carrier:** an unscaled, invisible iron golem.
  - It draws nothing: the 26.2 client skips the golem's crack layer when it is invisible (checked in
    `IronGolemCrackinessLayer`).
  - The model's hitbox, 4 x 5.6 x 4.6 blocks, covers the body and arms.
- **Gaze and movement, driven every tick.** Body and head turn to its target. It closes to 3.2 blocks and stands still
  while any clip plays.
- **The slam.** A slam that comes due waits for the current clip to finish, then the ring and the slam clip start
  together.
  - The clip rears up with both fists overhead while the cracks go hot yellow.
  - The fists hit the ground at 1.25 s, exactly the ring's 25 ticks.
  - Iron chips and a redstone flash burst where they land, along with the shockwave.
  - The state tint is put back after the impact.
- **The haymaker (new melee, replacing the golem's fling).**
  - It triggers within 4.6 blocks. The facing locks as it starts, and it connects 0.5 s in.
  - It hits everyone in front within 5.2 blocks for 44 and knocks them to its left, the way the backhand swings.
  - One every 2.2 s (1.7 s overloaded).
- **The pylons** stream their corrupt energy into the engine on its back, not its chest.
- **Overload (below 30%).**
  - It rears up, roars and beats its chest; the cracks turn orange for the rest of the fight.
  - The sparks fly from the engine.
- **Flinch:** on a hit, only between clips and at most once a second.
- **Hit flash:** the state tint is put back 12 ticks after a hit.
- **Death:** the corpse stand-in plays the death clip, collapsing as the engine coughs to a stop, every glow dark.

## Tests and pack

- **Unit tests:** pass.
- **Self-test** with MythicMobs and BetterModel on test server b: **585 passed, 0 failed**. Two new checks:
  - the Colossus wears the Wired Brute once, with its hitbox;
  - its carrier is an unscaled, invisible iron golem.
- **BetterModel** built the model on b (186 files).
- **Pack:**
  - sha1 `dc544430`, published to the local pack clone `occultech_texture_pack_v1.0`. You commit and push it.
  - The jar with that pack is in `run/plugins` and on b.
  - The review rig is gone from both servers.

## Not tried yet: check in a real fight

Nothing has been fought with a player. Things only a played fight shows:

- **Which side is the model's right.** The rig table assumes Blockbench +x is its right, as for the earlier bosses. If
  the haymaker's sparks or the slam's flash appear on the wrong side, flip the sign of `right` in
  `CorruptedColossus.point`.
- **The walk's pace** against the 1.6 s stride (0.32 attribute speed; 0.4 overloaded). If the knuckles and feet slide,
  the speed needs a nudge.
- **The haymaker's reach and knockback** at the 3.2-block standing distance.
- **Clip blends** between the walk and the attacks. Check that the pistons keep pumping through every blend.
- **The tints, the corpse, and the carrier staying invisible** (no poppy, no cracks).
