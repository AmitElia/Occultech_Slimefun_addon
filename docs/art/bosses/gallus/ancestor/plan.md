# Gallus, the Ancestor: art plan

Third start (2026-11-29). Every earlier Gallus direction and model (`../overhaul/`, the hen, the roosters, the rotted
rooster, the steel helmet) is set aside. The fight is in docs/design.md, "Gate: Gallus".

## The brief

- **The chicken jockey's prehistoric ancestor, evolving backwards.** Each phase is a step from dinosaur to chicken:
  big first, flying and bombing eggs in the middle, tiny at the end. That arc is locked by the user.
- **Full cartoon silly.** Squash and stretch, big readable shapes, exaggerated proportions, faces that react, the Rider
  mugging at the players. Grand through size, funny through timing and contrast.
- **The Rider is a comic sidekick** (no health bar), a baby zombie who dresses for each age: a caveman first, an
  aviator on the flier, and so on. He holds up picture signs before the big attacks.
- **Eggs:** splat eggs (a yolk puddle that slows) and hatch eggs (dino chicks).

## Four models, one at a time

Each model runs the full 8-session plan (docs/boss-art-sessions.md) before the next one starts. The Rider is built with
the first model and re-dressed for each later one.

| # | Model | Phase | Status |
|---|---|---|---|
| 1 | **The Ancestor**: a towering feathered dinosaur with a chicken's face (about 8 blocks), the caveman Rider, the fossil egg | 100-65% | session 7 ([s7_animation](s7_animation/README.md)), revised: the eggshell hat and hat_off ([r1_hat](r1_hat/README.md)); session 8 waits until models 2-4 are done; [s6_variants](s6_variants/README.md) approved; [s5_paint](s5_paint/README.md) approved; [s4_uv](s4_uv/README.md) approved; [s3_rig](s3_rig/README.md) approved; [s2_design](s2_design/README.md) approved, take A (the Rex) picked from [s1_concepts](s1_concepts/README.md) |
| 2 | **The Missing Link**: a lean flier with clawed wings and a long feathered tail, the aviator Rider | 65-35% | session 7 ([../missing_link/s7_animation](../missing_link/s7_animation/README.md)) approved; session 8 waits until models 3-4 are done; [s6_variants](../missing_link/s6_variants/README.md) approved; session 5 ([../missing_link/s5_paint](../missing_link/s5_paint/README.md)) approved after a revision: the underside, the neck and the wings ([../missing_link/r1_shape](../missing_link/r1_shape/README.md)); [s4_uv](../missing_link/s4_uv/README.md) approved; [s3_rig](../missing_link/s3_rig/README.md) approved; [s2_design](../missing_link/s2_design/README.md) approved; take A (the Archaeopteryx) picked from [../missing_link/s1_concepts](../missing_link/s1_concepts/README.md) |
| 3 | **The Broiler**: a giant plump modern chicken, too fat to fly, the rodeo cowboy Rider | 35-12% | session 7 ([../broiler/s7_animation](../broiler/s7_animation/README.md)) approved after a rework; session 8 waits until model 4 is done; [s6_variants](../broiler/s6_variants/README.md) approved; [s5_paint](../broiler/s5_paint/README.md) approved; [s4_uv](../broiler/s4_uv/README.md) approved; [s3_rig](../broiler/s3_rig/README.md) approved; [s2_design](../broiler/s2_design/README.md) approved; session 1, second start ([../broiler/s1_concepts](../broiler/s1_concepts/README.md)): C the Strongman picked after a silhouette fix; the first three takes were rejected |
| 4 | **The Last Cluck**: a real-size chicken jockey, the Rider's giveaway accessory, the eggs and dino chicks | 12-0% | session 7 ([../last_cluck/s7_animation](../last_cluck/s7_animation/README.md)): 12 jockey clips (pop, idle, trot, run, double_back, flutter, ruffled, peck, chicken_out, caught, sulk, lay_golden), 4 chick clips and 6 egg clips, light and quick where the Broiler was heavy, every frame on the floor, awaiting approval; [s6_variants](../last_cluck/s6_variants/README.md) approved: no sign (a chase has nothing to warn of), the flutter's feather puff, low-health ruffles and a plucked tail, shell shards for the eggs' bursts (26 / 10 / 6 displays), checked at night and under the hit tint; [s5_paint](../last_cluck/s5_paint/README.md) approved: painted in continuous tone (staggered feather rows, scutes, butter fluff, speckled shell, a crack, a gold shine), vanilla's faces kept, the crown showing his head inside a lit rim; [s4_uv](../last_cluck/s4_uv/README.md) approved: UVs at one texel per unit, vanilla's chicken face and baby zombie at 1x (the Rider rebuilt box for box with vanilla), sub-texel details moved to the texture; [s3_rig](../last_cluck/s3_rig/README.md) approved; [s2_design](../last_cluck/s2_design/README.md) approved (the shell-pants chick rebuilt); session 1 ([../last_cluck/s1_concepts](../last_cluck/s1_concepts/README.md)): three takes at real size (A the Spitting Image, B the Racing Jockey, C the Bantam) plus the eggs and three dino chicks; picked: B's runner hen with C's crown on the Rider, and the shell-pants chick ([pick.png](../last_cluck/s1_concepts/pick.png)), approved |

## Rules

The method lessons from earlier bosses still hold (docs/art/BOSS_STYLE.md, STYLE.md):
1. **Silhouette first:** every take judged as a black side view, then front and three-quarter, before any colour.
2. **Few, big, meaningful masses.** Every element is a named anatomical part or a mechanic's part; detail is texture.
3. **Slants are one rotated element, curves a few rotated elements; never stairs.** Round masses are chamfered.
4. **Feathers that hang or fan are planes** with cut-out tips.
5. **The vanilla anchor is exact:** vanilla's chicken face (beak, wattle, the tiny eye) at a whole scale, vanilla's baby
   zombie face on the Rider.
6. **Real anatomy under the cartoon:** a theropod balances its body over the hips with the tail as counterweight;
   thighs carry the mass; three forward toes and a small back toe.
7. **Cartoon shape language:** push the proportions (big feet, a deep chest, comically small arms, a huge head or a
   tiny one), one clear line of action per pose, no fussy parts.
8. **Compared against the shipped bosses** (Dread Riders, Corrupted Colossus, Brood Mother) at the same camera: never
   simpler or cruder than they are.
