# Gallus, the Broiler (model 3), session 3: rig and pose test

Made by `python bosses/broiler_s3.py` (run from `tools/art`), on the [session 2](../s2_design/README.md) design.
It uses model 1's rig tools (`ancestor_s3.py`).

- **Sheet:** [poses.png](poses.png) shows the finished rig in every key pose, in clay and flat colour.
- **Rig:** `occultech_gallus_broiler_rig.bbmodel`, a review model with one flat colour per material. It's never
  shipped.
- **Numbers:** [report.json](report.json) and [pivots.md](pivots.md).

## Draw cost: 28 displays

That's the lowest of the four models so far (model 1 draws 80, model 2 draws 38).
- **Free angles:** 393 cubes were already on a free angle, or a quarter turn from one (a box looks the same turned
  by a quarter turn, so its sides are swapped to match). The other two, rein pieces, were rounded onto the
  22.5-degree grid. No cube moved more than 11 degrees.
- **Tilted masses cost nothing:** the chest, belly, rump, neck, wings and drumsticks carry their tilt on the bone (a
  rest rotation), so every cube inside stays square to its bone.
- **Per bone:** every bone draws as one display, except the head, which draws three: the head itself plus the two
  rein pieces tied to the bill.

## Checks

- **Flicker:** none. The resolver nudged 304 cubes by fractions of a texel, most of them where a bevelled mass's
  core boxes and edge plates share a face.
- **Long cubes:** an item model stops at 48 units. The big masses (the chest, shoulders, belly, rump, waist, tail, the
  lower wings and the drumsticks) were cut into whole-texel pieces of 46 or less. That's 452 cubes from 395, with the
  shape and the display count unchanged.
- **Pivots:** every joint pivot sits in its joint. The Rider's right shoulder was 1.6 units off its arm, so it moved
  onto the arm's shoulder end (no change in shape).
- **Tags:** no unintended BetterModel tags. Only `ob_hitbox` is a tag.

## In BetterModel

Server b built the rig with no errors or warnings: 62 models loaded, one item model per bone and three for the head.
To try a pose in a real client: `/bm test occultech_gallus_broiler_rig belly_flop`. Any pose name works: idle, flex,
waddle, charge, flap_hop, belly_flop, slap_tell, slap, lay_egg or winded.

**How the poses are keyed.** Rotation keys are offsets from each bone's rest rotation, as in Blockbench. On top of
those:
- **A position key on the root** sets each pose on the floor. The hop is lifted 2 blocks, and the two floor poses are
  moved back over the spot it stood on.
- **A position key on `rider`** bounces him off in the hop and the belly-flop, and sets him on the floor in the damage
  window. It's turned into the frame of `rider`'s parent bone, so he lands where the renders show.
- **Scale keys:** the chest swells in the flex, and the body is squashed in the belly-flop and the damage window.

**Hidden bones:** `rider_hat_worn`, `rider_sign` and `laid_egg` start hidden. The renders show them in their poses,
but `/bm test` doesn't. In the fight, Mythic shows them with a part-visibility call (session 8).

Nobody has seen it in a real client yet.

## For session 4 (UV)

- **The faces:**
  - vanilla's chicken face at 6x on `head`, `bill_up`, `bill_lo` and `wattle`, with the eyes painted on (the eye
    marks go);
  - vanilla's baby zombie at 3x on `rider_face` and the Rider's `torso`.
- **One texel per unit,** with material zones:
  - the bird: the white plumage, the cream breast and belly, the shaded primaries at the fists, the comb, the orange
    legs and the claws;
  - the Rider: his vest, jeans and boots, the bandana, the hat, the reins and saddle, and the sign;
  - the egg.
- **Split masses:** the big masses are now in pieces, so their UVs must line up across each cut.
