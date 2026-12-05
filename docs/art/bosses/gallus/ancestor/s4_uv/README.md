# Gallus, the Ancestor (model 1), session 4: UV and material zones

Made by `python bosses/ancestor_s4.py [--server]` (run from `tools/art`), on top of the session 3 rig. It reads the
vanilla skins straight from the 26.2 client jar.

- **Sheet:** [sheet.png](sheet.png), in colour and in grey. It has seven views: three-quarter, front, side, a
  player's eye, the back from above, the face and the Rider.
- **Atlases:** `occultech_gallus_ancestor_rig.png` and its grey copy, and `occultech_gallus_fossil_egg_rig.png`
  (rendered in `colour/egg.png`).
- **Numbers:** [uv_report.json](uv_report.json).

## UVs

- **Density:** every visible face is mapped at one texel per model unit.
- **Atlas:** 1,745 islands on one 512 x 1024 atlas. Only 818 rows are used, so session 5 can trim it.
- **Buried faces:** the 13 faces that lie fully inside other cubes have no UV and are never drawn.
- **Half-clear texels:** none.
- **Draw cost:** 293 cubes and 80 displays, the same as session 3.

## The vanilla anchors, pixel for pixel

**The chicken's face** comes from 26.2's `chicken_temperate.png` at exactly 6 pixels per vanilla texel. I read the
real model (`AdultChickenModel`) out of the client jar:
- the head box is 4 x 6 x 3 at (0, 0);
- the beak is 4 x 2 x 2 at (14, 0), and our bill is split into two jaws, so each jaw takes half;
- the wattle (`red_thing`) is 2 x 2 x 2 at (14, 4).

Vanilla paints the chicken's tiny eyes on the head, so the eye cubes are gone.
- **Changed for it:** the eggshell hat sat over the eyes, so it now sits higher, on the crown, and is cocked less.
- **Changed for it:** the crest tuft rises from the hat's top.

**The Rider's face** comes from `zombie_baby.png` at exactly 3 pixels per vanilla texel.
- 26.2 has its own baby zombie model (`BabyZombieModel`), with a 6-cube head at (3, 3) and a 4 x 5 x 2 body.
- So the Rider is rebuilt as that model at exactly 3x, which makes him slightly bigger than session 3's 2.4x.
- The painted face replaces the eye and mouth cubes.
- His limbs and outfit are flat zones for now.

**A check:** a vanilla face is only laid on a cube whose sides weren't swapped by session 3's angle snapping. The
script stops if one was.

## Material zones (flat until session 5)

The colour idea: **a white chicken on a dinosaur's frame.**
- The plumage is vanilla's chicken white.
- Everything that is still dinosaur is bare, warm ochre skin: the tail, the shins and the tiny arms. Session 5 adds
  the scales.
- The feet are vanilla's chicken-leg orange.
- The rooster sickles are green-black.
- The hat is the fossil egg's amber.

| Zone | Colour | L* | Where |
|---|---|---|---|
| feather | 236 234 226 | 93 | the body, neck, thighs, hackle, covert fan |
| feather_tip | 200 196 186 | 79 | the tips of hanging and fanned feathers |
| belly | 206 184 140 | 76 | the underside |
| skin | 176 118 72 | 55 | the tail, the shins, the tiny arms |
| leg | 232 170 54 | 74 | the feet |
| claw | 64 54 50 | 24 | the claws and fingers |
| comb | 204 38 44 | 45 | the crest tuft |
| sickle, sickle2 | 40 56 52, 70 98 90 | 22, 39 | the rooster tail |
| shell | 224 160 72 | 70 | the eggshell hat |
| zskin | 78 130 62 | 49 | the Rider's limbs (his face and body are vanilla) |
| pelt, pelt_dark | 196 142 80, 74 48 30 | 63, 23 | the tunic and saddle; his hair |
| bone | 230 222 200 | 89 | the club and the hair bone |
| vine | 76 120 46 | 46 | the reins |
| wood, sign | 110 74 42, 224 200 150 | 35, 81 | the picture sign |
| amber, amber_dk | 222 134 34, 168 86 22 | 64, 46 | the fossil egg |

**Value check:** every pair of neighbouring zones is at least 12 L* apart. I checked 24 pairs.
- One pair was too close: the sign's stick against the Rider's green hand. The stick is now darker.

## In game

The textured review rig replaces the session 3 one on server b, which built it with no errors or warnings. To check the
pixel size in a real client: `/bm test occultech_gallus_ancestor_rig idle`. Nobody has viewed it in a real client yet.

## Notes

- **The renders:** the review renders leave out the hidden picture sign, as the game does.
- **The player's-eye view:** the renderer's backdrop cuts off the feet in that view. This is a renderer quirk, not the
  model.
