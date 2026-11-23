# Doppelganger art plan

The fight stays as it is (`boss/tier3/Doppelganger.java`). It copies the face, gear, name and weapon style of whoever
hurts it most, and it has three mechanics:
- **the Echo:** a dark copy runs its target's last 5 s of path;
- **Reflection:** for 3 s, hits on it are thrown back;
- **the Shattered Mirror** at half health: one reflection per player, and each player breaks their own.

## The brief (2026-11-21)

- **The body stays a convincing player.** No custom body: the art is around the copy.
- **The entrance:** it is a mannequin that floats slowly down, hung by strings. It can't be hurt while it descends.
- **The focus:** the dark echo and the battle effects.

## Direction (locked 2026-11-21): the Cut Strings

- **No prop.** Glowing strings come out of thin air. A blank, faceless figure spirals down on them, and it can't be
  hurt while it descends.
- **On landing,** the strings snap and your skin develops over it from the head down.
- **The tell:** a flash of string yanks its wrist before every blow.
- **The echo:** an ink copy with violet eyes runs your path, leaving fading afterimages of your poses.
- **Reflection:** no shell; it was removed on 2026-11-21 after the glass and mirror versions. At half health a copy
  forms behind each player.
- **Death:** it drains back to blank, and the strings haul it up.

## Technical basis

BetterModel 3.5 has player-limb bone tags: head, chest, waist and hip, upper arm and forearm, thigh and shin, plus
held-item bones. They draw a skin taken from a `ModelProfile`, and they work on any entity
(`RenderSource.of(entity, ModelProfile.of(uuid))`).

So the Doppelganger can be one model:
- the copied player's skin, with elbows and knees that bend, so a marionette can actually move;
- prop bones next to it: strings, the mirror or hands, glass.

**Requirement:** BetterModel `module.player-animation: true`. The user confirmed on 2026-11-21 that production can
turn it on.

**Catch:** Mythic's `model{}` mechanic takes no profile, so `integration/mythic` calls the BetterModel API itself.

**To prove in session 3:** whether the limbs also draw the copied armor, and whether the held-item bones show the
copied weapon.

## Sessions

| # | Session | Status |
|---|---|---|
| 1 | Concept and silhouette | locked 2026-11-21: take B, the Cut Strings ([s1_concepts](s1_concepts/README.md)) |
| 2 | Design lock and blockout | approved 2026-11-21: three rigs (boss 44 bones on the player template, echo 16, reflection 24), ten key moments ([s2_design](s2_design/README.md)) |
| 3 | Rig and pose test | approved 2026-11-21: review rigs built by BetterModel on server b (44 / 16 / 24 displays, no flicker); skin limbs need `module.player-animation: true`; `/occultech skinrig` for the in-game check ([s3_rig](s3_rig/README.md)) |
| 4 | UV and material zones | approved 2026-11-21: one 128 x 128 atlas per rig; shells and ink in the player-skin layout (the skin's own pixel size), props at one texel per unit; no half-clear texels ([s4_uv](s4_uv/README.md)) |
|   | | 2026-11-21: the shell of shards removed at the user's request (glass, then mirror, both rejected); boss rig 30 displays; the reflections' mirror fragments removed too (a reflection is just your skin, 12 displays) |
| 5 | Texture painting | approved 2026-11-21: porcelain mannequin, wet-ink echo with violet rim and ink tears, strings cooling to violet ([s5_paint](s5_paint/README.md)) |
| 6 | Variants and readability | approved 2026-11-21: neutral glows tinted per state (strings calm / tell / dying, echo eyes hunting / strike); a ghost-ink afterimage model whose tint steps down; the echo full-bright at night, the descent at light 12 ([s6_variants](s6_variants/README.md)) |
| 7 | Animation | approved 2026-11-21: ten boss clips (a 4.5 s float-down on strings that snap at touchdown, the tell's yank, the death's haul), echo rise / run / strike / sink, sinking afterimages; strings re-aimed every key ([s7_animation](s7_animation/README.md)) |
| 8 | Pack and in-game review | shipped 2026-11-21: the model drawn in the copied player's profile through BetterModel's API (`BossBody.wearModel`), strings and shells by part visibility, the tell's blow on the clip's contact, echo model with fading afterimages, a skinned corpse; pack sha1 d97d8821; self-test 586/2 (unrelated flakes) ([s8_ship](s8_ship/README.md)); the in-game sign-off is pending |
