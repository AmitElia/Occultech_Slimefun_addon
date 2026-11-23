# Lava lamp: plan

The first of the moving decor pieces (with the strobe and the fog machine). It shipped (session 8) as an
Occultech block: the item places a barrier and Occultech draws the BetterModel model there (no MythicMobs). The static
Christmas furniture is Nexo-only and is planned separately.

Working id: `lava_lamp`. Generator: `tools/art/decor/lava_lamp_*.py`.

## What makes a lava lamp read

1. **The silhouette:** a metal base, a glass vessel, a small cap. The classic (1963 Astro / Lava Lite) is an
   hourglass of two cones: the base narrows up to a collar, the glass bulges low and tapers to the cap.
2. **Wax you can see through the glass:** bright, opaque blobs in clear, tinted liquid. The contrast between the
   two colours is what reads from across a room.
3. **The motion:** a pool of wax melts over the bulb, a blob swells, necks, pinches off and rises slowly, cools at
   the top, flattens and sinks back; blobs stretch when they move and merge when they touch. Slow: a blob takes
   about 10-20 s to cross the real glass.
4. **Light:** the lamp glows from inside; the base and cap stay dark metal.

## Technical questions to settle (session 3)

- **See-through glass in game.** BetterModel item displays and our shared atlas: the GT's glass went opaque because
  the flat-colour atlas forced alpha 255. The lamp needs its own glass texture with real alpha, and a check of how
  translucent item displays sort against the wax inside.
- **Glow.** Wax and liquid full-bright (BetterModel brightness / `glow_` bones) so the lamp looks lit at night.
- **Real light.** BetterModel models emit no light; the Mythic skill places a `minecraft:light` block at the lamp
  and removes it on pick-up (check it on Folia/Canvas as well as Paper).
- **Display budget.** Each distinct rotation in a bone costs a display. The blockout's 8-sided forms use eight
  turns per slanted band; session 3 measures the real count and merges where it can.
- **The blob motion with one clip per model.** BetterModel plays one clip per model, so all the wax moves in one
  looped clip (or the wax is its own model beside the lamp model, as the Orrery does with its meteors).

## Sessions

| # | Session | Delivers | Status |
|---|---|---|---|
| 1 | Concept and silhouette | 2-3 takes as blockouts, size next to a player | approved 2026-11-22: take A, with a smaller base, bigger glass, square ([s1_concepts](s1_concepts/README.md)) |
| 2 | Design lock and blockout | the chosen take refined: final profile, clean seams, wax volumes, the click box; colourways listed | approved 2026-11-22: square, exact corners, table size (1.14 blocks) ([s2_design](s2_design/README.md)) |
| 3 | Rig and in-game spike | bones (base, glass, wax blobs, cap); loads in BetterModel on server b; glass alpha, glow and light-block tests | done 2026-11-23: 8 displays, half-clear glass (dither rejected), glow_ wax, glass brightness, light 12 placed/removed by setblocktype ([s3_rig](s3_rig/README.md)) |
| 4 | UV and materials | atlas, glass/liquid/wax/metal zones, value check | done 2026-11-23: 48 a block, 256x128 atlas, six zones; in value the wax vanishes behind the glass, so session 5 paints a dark-red rim ([s4_uv](s4_uv/README.md)) |
| 5 | Paint | metal finish, glass highlights, wax shading | done 2026-11-23: painted in model space; wax core-to-rim bands (reads in grey), straight glass streaks, copper gleam; checked in game; faint corner specks left as a known issue ([s5_paint](s5_paint/README.md)) |
| 6 | Variants | colourways (wax + liquid pairs), off/warming/on looks | done 2026-11-23: 7 colourways (all read in value), off/warming/on; in game the off wax still glows (glow_ bones), so off needs its own model ([s6_variants](s6_variants/README.md)) |
| 7 | Animation | the wax loop, authored as motion (rise, neck, pinch, merge, sink), lit GIF review | done 2026-11-23: 28 s idle loop, pool + four blobs each with its own cycle; plays in game, survives restart, no glass flicker ([s7_animation](s7_animation/README.md)) |
| 8 | Ship (in Occultech) | place/pick-up, light, click to switch on/off, survives restart, real client | done 2026-11-23: an Occultech block (barrier + BetterModel prop + light), 7 colourways on/off, admin give command; survival place, switch, pick-up, chunk reload and restart checked; self-test 593/0 ([s8_ship](s8_ship/README.md)) |
