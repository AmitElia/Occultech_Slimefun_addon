# Gallus art plan

Gallus, the Hollow Jockey, is the final boss: the tier-3 gate. The fight was reworked on 2026-11-28 to be the most
intricate in Occultech (docs/design.md, "Gate: Gallus"):
- **two linked bodies** all fight: Gallus and the Rider, each with a bar (wing guard, the Rider's rally, remount heals);
- **the crow**, a three-step countdown before every big attack (Grand Joust, Egg Storm, False Dawn), which enough
  damage to the head can choke;
- **eggs, boon or army:** broken, an egg gives a short fight-only boon; left alone, it splats, cracks into a chick
  jockey or hatches an echo of an earlier gate boss;
- phases: the Joust, Unhorsed, the Hollowing, and the Last Cluck, where it ends as a real-size chicken jockey running
  away.

## The brief (2026-11-28)

- **Start true, move away as the fight goes on.** The look follows the fight from funny to dread:
  1. **The Joust:** clearly the chicken jockey. Vanilla chicken proportions and face at ghast size, feathers in
     clumps, ritual bindings; a baby-zombie knight in a helmet too big for him, with a lance and a banner.
  2. **Unhorsed:** without the Rider the bird turns out to be a real animal, closer to a rooster: spurs, sickle tail
     feathers, a neck it stretches out. Feathers shed, bindings break.
  3. **The Hollowing:** the departure, the part that doesn't look like vanilla.
  4. **The Last Cluck:** back to plain vanilla, a small chicken running away.
- **The mechanics show on the body:** the comb has three teeth that light one per crow (the countdown); the Rider's
  lance, banner and pointing arm tell which crowed attack comes; the wing guard is a pose; eggs read by colour.
- **Keep clear of the Dread Riders,** the tier's other rider-on-mount boss, by the change of shape mid-fight.

## Restart (2026-11-29)

After the session 5 review (the hen's and the rooster's shapes were off, and the rotted rooster looked like a
downgrade, with boxes that made no sense), sessions 1 to 5 below are set aside. The model work restarts from session 1
under [restart/design_brief.md](restart/design_brief.md): research, a diagnosis, rules, and silhouettes first. The
restart's session 1 is [restart/s1_concepts](restart/s1_concepts/README.md).

| # | Restart session | Status |
|---|---|---|
| 1 | Concept and silhouette | three takes per form ([restart/s1_concepts](restart/s1_concepts/README.md)); picked hen A, rooster C, rotted B (2026-11-29) |
| 2 | Design lock | six rigs: every angle on a bone, feathers as true planes, whole-texel sizes, one display per bone (hen 12, rooster 48, hollow 47); the hollow built on rooster C's body ([restart/s2_design](restart/s2_design/README.md)); approved 2026-11-29 |
| 3 | Rig and pose test | six review rigs built by BetterModel on server b, no errors; one item model per bone (hen 12, rooster 48, hollow 47), planes kept two-sided, no flicker, poses as clips ([restart/s3_rig](restart/s3_rig/README.md)); approved 2026-11-29 |
| 4 | UV and material zones | one atlas per model at one texel per unit (hen 256, rooster and hollow 512, Rider 128); vanilla's chicken on the hen at 5 pixels a texel, the zombie face on the Rider, the rooster's face painted; value check passes; built by BetterModel on server b ([restart/s4_uv](restart/s4_uv/README.md)); approved 2026-11-29 |
| 5 | Texture painting | feather planes cut to shape (pointed, a lit shaft, ragged on the hollow), body feathers as clusters along the form in world space, the rooster a red junglefowl, the hollow's ribs lit violet, the hen vanilla's pixels; built by BetterModel on server b ([restart/s5_paint](restart/s5_paint/README.md)) |
| 6 | Variants and readability | |
| 7 | Animation | |
| 8 | Pack and in-game review | |

## Sessions (first attempt, set aside)

| # | Session | Status |
|---|---|---|
| 1 | Concept and silhouette | three takes on where the Hollowing goes ([s1_concepts](s1_concepts/README.md)); take 2 mixes them: a more detailed vanilla chicken, take B's gold-and-green rooster, a black rooster rotted to the bone, take A's steel helmet ([s1_take2](s1_take2/README.md)); approved 2026-11-28 |
| 2 | Design lock and blockout | six rigs (hen 63 cubes / 15 bones, rooster 80 / 32, hollow 86 / 33 on the rooster's bone names, Rider 28 / 10 with an 8-unit head, two eggs), key poses for each ([s2_design](s2_design/README.md)); approved 2026-11-28 |
| 3 | Rig and pose test | six review rigs built by BetterModel on server b, no errors; one display per bone (hen + Rider 25), no flicker, poses as clips ([s3_rig](s3_rig/README.md)); approved 2026-11-28 |
| 4 | UV and material zones | one atlas per model at one texel per unit (hen, rooster, hollow 256 x 256; Rider 128; eggs 64); vanilla's chicken pixels on the hen at 5 a texel, vanilla's zombie face on the Rider; value check passes ([s4_uv](s4_uv/README.md)); the hollow reworked (front feathered, ribs in a torn flank, wings of equal span); approved 2026-11-28 |
| 5 | Texture painting | painted: the hen's detail in vanilla's 5x5 pixels, feather-tip rows on the rooster and the hollow, the gold hackle mane, slanted ribs over a fire in tongues, the eggs' crack and three boss faces ([s5_paint](s5_paint/README.md)) |
| 6 | Variants and readability | |
| 7 | Animation | |
| 8 | Pack and in-game review | the fight rework is implemented here, with the model |
