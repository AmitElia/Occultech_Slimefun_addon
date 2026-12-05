# Gallus, session 8f: shared effects and release

Plan: [../plan.md](../plan.md). Before: [../s8e_last_cluck](../s8e_last_cluck/README.md). Effects: E6 in
[../../effects/e6_shared](../../effects/e6_shared/README.md).

The last part of the ship: E6's shared effects and sounds on all four forms, the balance and self-test pass, and the
resource pack published. What's left is the played fight in a client.

## Showcase

Rendered by `tools/art/bosses/gallus_showcase.py` in the review studio's dark set and cameras, relit for a showcase:
the key, fill and rim are placed round each shot's camera and sized to the bird (`look: studio` in
`bosskit/blender_texture_render.py`; the old fixed lights sat inside the big forms). No text, no scale figure. Shots
are posed by the effect sessions' own scene code, plus character beats played from the clips.

- [gallus_phases.gif](gallus_phases.gif) (44 MB; [360 × 270 copy](gallus_phases_small.gif), 19 MB): each form in
  character (the Ancestor's roar and seed pecking, the Missing Link's screech, the Broiler's flex and waddle, the Last
  Cluck running, pecking, chickening out), the three transformations, the catch, the golden egg and the sulk.
- One reel per form, every attack with its warning and effects:
  [the Ancestor](gallus_attacks_ancestor.gif), [the Missing Link](gallus_attacks_missing_link.gif),
  [the Broiler](gallus_attacks_broiler.gif), [the Last Cluck](gallus_attacks_last_cluck.gif).

## E6: hit feathers and the low-health shed

- **Hit feathers:** 1-3 feathers and a small puff off the chest on a hit (spaced out so a fast weapon doesn't flood
  them), sized to each form (the `feather` size in `Gallus.Form`).
- **The low-health shed** (30% of a form's own health): a burst of 14 feathers from the chest with the shed sounds.
  - **The Ancestor:** on its ruffle hit (8b), now with E6's sounds (`Gallus.shedSounds`).
  - **The Missing Link** (new): it loses feathers (`FEATHERS_LOST`), sheds, then shows the low-health look (`LOOK_LOW`).
    The low flag is saved with the fight, so a resumed fight keeps the look.
  - **The Broiler** (new): the same, standing still for a second while the clip plays.
  - **The Last Cluck:** its `ruffled` shake (8e).

## Sounds

Each form has its own chicken voice, pitched to its size (`Gallus.Form`):

| Form | Voice | Pitch | Footfalls |
|---|---|---|---|
| Ancestor | `entity.chicken` | 0.55 | heavy, every 13 ticks while walking |
| Missing Link | `entity.chicken_picky` | 0.8 | none (it flies) |
| Broiler | `entity.chicken` | 0.6 | heavy, every 12 ticks |
| Last Cluck | `entity.chicken` | 1.0 | light, every 6 ticks |

- **Idle:** the form's ambient cluck every 6-12 s while it's calm (not mid-attack, dazed or changing). The Last Cluck
  is calm only while it runs.
- **Footfalls:** `entity.chicken.step`, plus `entity.hoglin.step` under the heavy forms.
- **The catch:** the Last Cluck's death squawk when it's caught.
- The clips' own sounds (impacts, wings, eggs) were put in their Mythic skills in 8a.

## Balance

`/occultech balance` grades every Gallus mechanic. All four forms declare theirs when Gallus loads, so the report
lists all of them:

- telegraphed tier-3 attacks: raw 44-54 (stomp 52, belly flop 54, charge 48, peck, egg bomb, swoop and slap 46);
- the untelegraphed ones (the Rider's club, 36) fall in their band;
- the dino chick's bite (26) is in the add band.

## The pack

- **Published:** `src/main/pack/occultech-pack.zip`, sha1 `b0b7d902b507fb9271c4429e5736eb8e60ef4d7d`.
  - It adds 364 Gallus files: the four forms, the chick, the eggs and the fossil egg.
  - Nothing was removed or changed.
- **The pack clone:** `occultech_texture_pack_v1.0` is updated but **not pushed**.
- **BetterModel on run-folia:** `use-obfuscation` is now `false`. With it on, the build.zip's bone files got scrambled
  names that the pack's other parts couldn't be checked against.
  - Mythic's example models (`blue_wizard`, `demon_knight`) are filtered out of the build before `build_pack.py`.
- **The plugin jar** was rebuilt after the pack, so its sha1 matches.

## Checked

- **Unit tests:** 79 run, 0 failed.
- **The self-test on Folia:** 631 passed, 0 failed.
  - The full Gallus run: Ancestor → Missing Link → Broiler → Last Cluck, caught, golden egg, victory.
  - "The pack is served and matches its hash."
- **Mythic logged no errors** for any Gallus skill.

## Open

- **The played fight.** The boss ship checklist needs a fight played past every mechanic's first use. The self-test
  has no players, so these have only run with nobody there:
  - the aimed attacks: the bomb run, the swoop, the screech, the charge and the slap;
  - the Last Cluck's chase, the seeds, and the chick bites.
- **Nothing seen in a client yet.** Things to look at:
  - **the Broiler's laid-egg swap** (the model's egg becomes a vanilla egg item);
  - **the fossil egg's colour;**
  - **the handover heights** between the Missing Link's flight and floor clips.
- **`run/` and `run-mythic-b`** still hold old review rigs. Only run-folia has the shipped models.
