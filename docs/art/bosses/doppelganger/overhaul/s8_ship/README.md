# Doppelganger, the Cut Strings: session 8 (ship)

**Script:** `python tools/art/bosses/doppel_ship.py`, run after `doppel_s7.py`.

**Previews:** lit GIFs of every clip are in [../s7_animation/](../s7_animation/).

**Showcase:** [doppelganger_showcase_s4murai.gif](doppelganger_showcase_s4murai.gif) shows the fight in S4MURAI's skin,
both layers, made by `python tools/art/bosses/doppel_showcase.py <skin.png> <name>`:
- the descent on strings, the snap, and the skin developing;
- idle, a walk, and the strike with its string tell;
- the echo running past, leaving afterimages that fade and sink;
- reflection and the half-health burst;
- the death haul.

## Server requirement

**BetterModel `module.player-animation: true`.** Without it, BetterModel builds and draws no skin limbs, and the
model's body shows nothing.
- The user confirmed on 2026-11-21 that production can turn it on.
- Our pack carries BetterModel's limb and armor assets: about 1.2 MB of the pack's 6.2 MB.

## What shipped

`src/main/models/`, installed by `MythicPackInstaller`:

| Model | Bones | Clips |
|---|---|---|
| `occultech_doppelganger` | 34: 12 skin limbs, 12 porcelain shells, 6 strings, item bones, hitbox | `spawn`, `idle`, `walk`, `strike`, `bow`, `fire`, `reflection`, `shatter`, `flinch`, `death` |
| `occultech_doppelganger_echo` | 17 | `rise`, `run`, `strike`, `sink` |
| `occultech_doppelganger_echo_ghost` | 17 | `fade_run`, `fade_run2`, `fade_strike` |

- **The strings and the shells start hidden.** The fight shows and hides them by part visibility, on the timings in
  session 7's `visibility.json`.
- **There's no `tag_name` bone.** The carrier's own name tag shows the copied name.
- **A reflection needs no model.** A Mannequin wearing the owner's profile is already one.
- **The ship script refuses** half-clear texels, near-zero scale keys, a glow bone whose name would clash once
  BetterModel drops its `glow_` tag, and a missing hidden part.

## How it is drawn

The Doppelganger doesn't use a Mythic body: Mythic's `model{}` mechanic can't pass a skin.
- **`BossBody.wearModel`** (in `MythicBody`) puts the model on the Mannequin carrier through BetterModel's API, with
  the copied player's profile (`ModelProfile.of(player)`). BetterModel reads that player's armor live, so the copy
  changes gear when they do. Their items are never touched.
- **The carrier** is invisible and wears nothing.
- **A new target** means a new face: the model is put on again in the new skin.
- **`BetterModelVisuals.wear`** remembers whose skin a carrier wore, so the corpse (`corpse`) keeps that face.
- **`BossFight.prop`** registers moment props (afterimages); any still standing go when the fight ends.

## The fight (`Doppelganger.java`)

**The arrival:**
- The model plays `spawn`, held at block light 12.
- At touchdown (4.5 s) the strings snap one by one with a pluck. The shells come off from the head down as your skin
  develops.
- It can't be hurt until 5.0 s, and it starts to fight at 5.9 s.
- It has no name tag while it descends; its name appears when it takes your face.
- Without the model, the Mannequin itself floats down the same 4 blocks.

**Blades:**
- **The tell:** the right wrist's string shows (tinted warm white), `strike` plays and a pluck sounds.
- **The blow lands at 0.55 s** if you're still within 3.4 blocks. Then the string goes.
- It stands still while it strikes.

**Bows:** `bow` plays, and the arrow leaves at 1.18 s, on the loose.

**Flame weapons:** `fire` loops while the cone burns.

**Reflection:** `reflection` holds, and the model glows white for the window.

**Half health:** `shatter`, then the reflections.

**A hit:** `flinch`, between clips, at most once a second.

**The echo:**
- An invisible Mannequin wears the echo model, drawn full-bright, with violet eyes.
- It plays `rise`, then `run`.
- On a blow it plays `strike`, and its eyes flare pink-white.
- At the path's end it plays `sink`, then goes.

**Afterimages:**
- Every 6 ticks of the run, a ghost prop is left in a frozen stride.
- Its tint steps down: fresh, then fading at +6, then faint at +12.
- It is removed at +30, as its sink clip ends.

**Death:** the corpse, in the same skin, plays `death`:
- the shells come back from the feet up;
- the strings drop in at 1.0 s, tinted deep violet, and haul it up.

## Tests and pack

- **Unit tests:** pass.
- **Self-test on server b**, with MythicMobs and BetterModel: two runs, 585/3 and 586/2.
  - The failures differ between the runs, and none involve the Doppelganger. Run 1: the Abyssal Helm ritual, plus an
    egg on the ground at the Abyssal Warden. Run 2: the crash-recovery ritual. This is the known async-storage race:
    each one passed in the other run.
  - **Three new checks pass:**
    - it can't be hurt while it descends;
    - it wears its model once, with its hitbox;
    - its carrier is an invisible Mannequin wearing nothing.
  - The echo checks pass too.
- **BetterModel** built all three models on server b with no errors.
  - For that build, the racer mount's models were set aside so they stay out of the Occultech pack, then put back.
- **Pack:**
  - sha1 `d97d8821`, published to the local pack clone `occultech_texture_pack_v1.0`. You commit and push it.
  - The jar with that pack is in `run/plugins` and on b.
  - The review rigs are gone from both servers.

## Not tried yet: check in a real fight

Only a played fight shows these:

- **The skin and armor on the limbs**, and whether the item bones show the copied weapon. If the weapon is missing,
  the carrier can hold a copy instead.
- **Whether BetterModel's red hit flash reaches the skin limbs.**
- **The descent:** whether the strings swing and snap as intended, and whether the skin develops head to toe.
- **The walk's and the echo's run pace** against their speeds (0.3 and 0.45 blocks a tick).
- **The tell's timing:** whether the blow at 0.55 s gives enough warning.
- **The afterimages' density:** one every 6 ticks may be too many on a long path.
