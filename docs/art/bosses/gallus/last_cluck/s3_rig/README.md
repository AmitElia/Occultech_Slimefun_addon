# Gallus, the Last Cluck (model 4), session 3: rig and pose test

Made by `python bosses/last_cluck_s3.py` (run from `tools/art`), on the [session 2](../s2_design/README.md) design.
It uses the rig tools of models 1-3 (`ancestor_s3.py`), for all three of this model's rigs.

- **Sheet:** [poses.png](poses.png) shows the finished rigs in every key pose, in clay and flat colour.
- **Rigs:** these are review models with one flat colour per material, never shipped:
  - `occultech_gallus_last_cluck_rig.bbmodel`
  - `occultech_gallus_chick_rig.bbmodel`
  - `occultech_gallus_egg_rig.bbmodel`
- **Numbers:** [report.json](report.json), and `pivots_<rig>.md` for each rig.

## Draw cost

| Rig | Cubes | Displays | Session 2 |
|---|---|---|---|
| The jockey | 188 | **22** | 26 |
| The chick | 164 | **10** | 14 |
| The egg | 213 | **4** (one shown at a time, two with the splat's puddle) | 4 |

These are the cheapest rigs of the four models: the Broiler draws 28 and the Ancestor 80.
- **One display per bone, on every bone.** Every cube is on a free angle or a quarter turn from one.
- **The largest move was 7.5 degrees:** the outer toes went from 30 to the 22.5 grid.
- **The tilted masses cost nothing:** the body, neck, head, tail, legs and the seated Rider carry their tilt on the
  bone.
- **Session 2's estimate was high:** the extra displays came from the toes and the crown, and they now sit on their
  bones' grid.

## Checks

- **Flicker:** none in the jockey or the chick. The resolver nudged 98 and 89 cubes by fractions of a texel, mostly
  where a bevelled mass's core boxes and edge plates share a face.
- **The egg's flicker check:**
  - The three egg variants sit in exactly the same spot, so the egg's raw count of shared faces is high (1,098).
  - All of those pairs are between variants, which are never shown together.
  - The resolver works on each variant on its own, and each one is clean.
- **Long cubes:** none. Nothing is near the 46-unit limit at this size.
- **Pivots:** every joint pivot sits in its joint.
- **Tags:** no unintended BetterModel tags. Only `ob_hitbox` is a tag.

## In BetterModel

Server b built all three with no errors: 64 models loaded.
- **Item models:** one per bone. The jockey has 22, the chick 10, and the egg 4 (splat, hatch, golden, yolk).
- **The warnings in the log are not from these rigs.** They're Mythic's `blockTypeInRadius` warnings from other packs
  on that server.

To try a pose in a real client:
- `/bm test occultech_gallus_last_cluck_rig run`. The jockey's poses: idle, run, flutter, double_back, peck,
  chicken_out, pop, caught or lay_golden.
- `/bm test occultech_gallus_chick_rig bite`. The chick's poses: idle, hatch, run or bite.

**How the poses are keyed.** Rotation keys are offsets from each bone's rest rotation. On top of those:
- **A position key on the root** sets each pose on the floor. The flutter is lifted 1 block.
- **A position key on `rider`:**
  - bounces him off the saddle in the flutter;
  - sets him on the floor beside the hen in `caught` and `lay_golden`.
  - It's turned into his parent bone's frame, so he lands where the renders show.
- **A position key on `last_feather`** lifts the feather in `caught`.
- **A position key on the chick's `body`** sinks it into the trousers at the hatch.

**Hidden bones:** `golden_egg`, `last_feather`, the chick's `shell_hat`, and the egg's `hatch`, `golden` and `yolk`.
The renders show them in their poses, but `/bm test` doesn't. In the fight, Mythic shows them (session 8).

Nobody has seen these in a real client yet.

## For session 4 (UV)

- **The faces:** vanilla's chicken face at 1x on `head`, `bill_up`, `bill_lo` and `wattle`, and vanilla's baby zombie
  at 1x on `rider_face` and `torso`. Both use vanilla's own texel layout, with the eyes painted on (the eye marks go).
- **Material zones at one texel per unit:**
  - the hen: white plumage, the cream breast, the shaded primaries, the comb, the orange legs and the claws;
  - the Rider: his shirt, trousers and skin, and the crown's gold, darker gold and jewel;
  - the chick: the fluff, its darker wings and tail, the green spines, the beak, the eyes;
  - the eggs: the shell (shared by the chick's trousers and hat), the speckle, the gold and the yolk.
- **At 1x the texture is the detail.** Every face is only a few texels, so feather layering, the fluff and the shell's
  speckle have to read at that size.
