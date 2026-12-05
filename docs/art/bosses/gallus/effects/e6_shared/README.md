# Gallus effects, E6: the shared rules

Made by `python bosses/gallus_fx_e6.py [scene ...] [--keys] [--at=t1,t2 --check=dir]` (run from `tools/art`, on
E2's toolkit and E3's renderer). Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png), the hit feathers and the low-health shed on all four forms, one row each.
- **GIFs:** [ancestor_hits](ancestor_hits.gif), [link_hits](link_hits.gif). The Broiler's are E4's
  [hits](../e4_broiler/hits.gif) and the Last Cluck's are E5's [flutter](../e5_last_cluck/flutter.gif).
- **Sounds:** [sounds.yml](sounds.yml), every effect from E1 to E6.
- **Numbers:** [report.json](report.json).

## Hit feathers and the shed

Every form follows the same rule, at its own size:

| Form | Feather | Each hit (`flinch`) | The low-health hit |
|---|---|---|---|
| the Ancestor | 1.6 blocks | 2-3 feathers knocked off the front of the body, a small puff | the ruffles show (`ruffle`, `ruffle_neck`) and 10 feathers burst out in a ring, a puff |
| the Missing Link | 1.4 | 2-3, in the air; they drift all the way down | `feathers_lost`: two out of each wing (where `loose_left`/`loose_right` were) and 8 more in a ring through the shudder, a puff |
| the Broiler | 1.9 | 3 off the chest (E4) | the shake throws 14 (E4) |
| the Last Cluck | 0.45 (vanilla) | crits and the flutter's 8 (E5) | the shake: 14 and a puff (E5) |

Feathers are vanilla's `minecraft:feather` on item displays, thrown up and out, then E1's drift: they sway down, land
flat, lie a moment and shrink away. **Cost:** at most 18 displays, in the Ancestor's low-health hit.

The plugin rolls the count (1-3, at most one hit's worth every 0.5 s, so fast weapons don't flood the arena) and
spawns them at the front of the body bone.

## Sounds

[sounds.yml](sounds.yml) lists every effect with its sound events, times (in the clip's own seconds), volume and
pitch. All 46 events are in the 26.2 jar (`SoundEvents`, and the chicken voices in `chicken_sound_variant`).

- **Pitched to the size.** Each form has a base pitch (the Ancestor 0.55, the Missing Link 0.8, the Broiler 0.6,
  the Last Cluck 1.0, the chicks 1.4). An entry's `x0.9` means the base times 0.9. The client clamps pitch to 0.5-2.0,
  so the Ancestor sits near the floor of the range.
- **Voices.** The Missing Link uses vanilla's picky chicken voice (`entity.chicken_picky`), scratchier, as a flier
  should be. The other three use the classic voice, and the chicks use the baby's. The picky voice has no step of
  its own: every form steps with `entity.chicken.step`.
- **Weight from the heavy sounds.** Impacts are the mace's `smash_ground_heavy`, `big_fall`, the ravager's and hoglin's
  steps, the wind charge's burst. Eggs are the turtle and sniffer egg sounds; wings are the ender dragon's flap
  (big forms) and the parrot's flutter (the shudders, the Last Cluck).
- **The jokes stay small.** The roar's "bawk." is a vanilla chicken at pitch 1.6, the screech's "hic!" a picky hurt at
  1.9: a tiny sound where a big one should be, right after the real hit (the gusts) is heard.

## For the plugin (session 8)

- Play the sound at the bone the entry names (`from`), else at the carrier.
- Entries with a `note` and no `at` are driven by events (a landing, a footfall, a hit) rather than clip times.
- Hostile category for the boss, so players who turn hostile sounds down hear less of it.

## Not checked yet

- Nobody has heard these in a real client: the pitches are chosen from the sizes, not by ear.
- The hit feathers haven't been seen in a real client either.
