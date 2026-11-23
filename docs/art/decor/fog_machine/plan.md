# Fog machine: plan

The third moving decor piece, after the [lava lamp](../lava_lamp/plan.md) and the [strobe](../strobe/plan.md). It
shipped (session 8) the way they did: an Occultech block whose model BetterModel draws (no MythicMobs), with the effect run from
the block code.

Working id: `fog_machine`. Generator: `tools/art/decor/fog_*.py`.

## What makes fog read

1. **The fog, not the box.** What people want is fog rolling across the floor and catching the strobe beams. The
   machine is a prop; the fog has to look soft and real, not like particle confetti.
2. **A source.** Fog comes out of somewhere visible (a nozzle jet, a slot, a rim) and then spreads, settles and
   fades. A fog that just appears everywhere reads as a weather effect.
3. **The rhythm.** Real foggers warm up, burst, pause and burst again. The pause is part of the look.
4. **Low or high.** Low fog hugs the floor (dry ice); a jet rises and hangs as haze. Each is a different mood.

## The hard part: the effect (session 2)

Minecraft has no real volumetric fog. The candidates, to be tried in game on server b:

- **Particles:** campfire smoke (tall, slow, soft), white smoke, cloud, poof. Cheap to send, but they read as puffs and
  die young; lots of them cost the client.
- **Fog sprites:** see-through, full-bright, soft-edged flat cards that always face the player (billboards), moved
  and faded by display interpolation. A few large sprites can make a soft continuous layer, and the server sends a
  move once per sprite, not every tick.
- **A mix:** particles for the jet and the wisps at the source, sprites for the layer that spreads and settles.

The questions: how soft it can look, how it sorts against the strobe beams (both are see-through), how many
sprites one machine can afford, how far the fog may spread (blocks around it, through doors?), and that it stays
off-limits for griefing (no blindness, nothing that hides players in PvP areas: decor only).

## Sessions

| # | Session | Delivers | Status |
|---|---|---|---|
| 1 | Concept and silhouette | 3 takes as blockouts, each with the shape of its fog, size next to a player | done 2026-11-23: stage fogger (jet), dry-ice chiller (low fog), cauldron fogger (spills over the rim) ([s1_concepts](s1_concepts/README.md)); approved: take A, the stage fogger |
| 2 | Fog effect spike | particles vs sprites vs a mix in game; softness, sorting with the strobe beams, cost, spread | done 2026-11-23: fog sprites chosen (billboarded item displays, soft puffs fading through four strengths, lit at least to block light 10); particles read as confetti; no clash with the strobe beams ([s2_spike](s2_spike/README.md)) |
| 3 | Design lock and blockout | the chosen take refined, its outlet where the fog leaves, the click box | done 2026-11-23: fits one block, outlet 0.15 up on the front so the cloud lies at knee height, bones body / fan / glow_heater / glow_led, faces the way the player places it ([s3_design](s3_design/README.md)) |
| 4 | Rig, UV and materials | bones (fan, flap, lights), atlas, value check | done 2026-11-23: bones body / fan / glow_heater / glow_led (4 displays), 48 a block on one atlas, nine zones all 12+ L* apart, the fluid window the only half-clear part ([s4_uv](s4_uv/README.md)) |
| 5 | Paint | casing, outlet, lights | done 2026-11-23: casing, sooty nozzle, amber fluid window, hot heater ring, screen; seen in game at night with its fog, fan spin confirmed ([s5_paint](s5_paint/README.md)) |
| 6 | Variants | fog colours (tinted fog, like the strobe's lights), casings if wanted | done 2026-11-23: nine pale fog colours + party, tinted through the puffs' custom model data colour, one casing; all read at night; row of ten checked in game ([s6_variants](s6_variants/README.md)) |
| 7 | Animation and fog cycle | warm-up, burst, pause; the machine's moving parts and lights in time with the fog | done 2026-11-23: 15 s cycle (warm-up 3, burst 5, pause 7), fan clips `cycle` and `run`, heater and LED tints for the block code; lean sprites 7 updates each instead of 20 (in game) ([s7_cycle](s7_cycle/README.md)) |
| 8 | Ship (in Occultech) | placement, right-click modes (off, low, burst, continuous), pick-up, survives restart, real client | done 2026-11-23: an Occultech block (barrier + BetterModel prop turned to the placing facing + fog sprites), 10 fog-colour items, right-click Bursts / Steady / Off with the fan, heater and LED on the timeline; survival placement, modes, party, restart and pick-up checked; self-test 605/0 ([s8_ship](s8_ship/README.md)) |
