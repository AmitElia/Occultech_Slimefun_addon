# Gallus restart, session 4: UV and material zones

Made by `python tools/art/bosses/gallus_r4.py <client folder> [--server]`, on top of the approved session 3 rigs
([../s3_rig](../s3_rig/README.md)). The client folder holds the 26.2 client's `assets/`, for vanilla's chicken and
zombie skins.

**Review sheets** (colour above, value below): [hen with the Rider](hen/sheet.png), [rooster](rooster/sheet.png),
[hollow](hollow/sheet.png), [eggs](eggs/sheet.png). Each sheet shows these views:
- back, front, side;
- three-quarter (hero);
- from a player's eye height;
- a head close-up.

The hollow's sheet adds a view from below. **Atlases:** `*_rig.png` and their greyscale twins. **Numbers:**
[uv_report.json](uv_report.json).

## Atlases

| Model | Atlas | Islands | Vanilla or painted islands | Planes | Fill |
|---|---|---|---|---|---|
| hen | 256 x 256 | 219 | 40 (chicken_temperate at 5 pixels a texel) | 18 | 70% |
| Rider | 128 x 128 | 165 | 6 (zombie head, 1 pixel a texel) | 0 | 47% |
| rooster | 512 x 512 | 944 | 2 (the face) | 148 | 66% |
| hollow | 512 x 512 | 1182 | 3 (the face, the skull's socket) | 126 | 64% |
| egg | 64 x 128 | 207 | 0 | 0 | 34% |
| Hollow Egg | 64 x 256 | 224 | 0 | 0 | 49% |

- **One texel per model unit on every face.** Session 2's whole-texel sizes make this exact; the script stops if any
  face is off the grid.
- **Faces nothing can see are left out** (3 to 30 per model). They get no texture, so they are never drawn.
- **Every feather plane has an island per side.** Session 5 can then cut its point and ragged edges and paint the top
  and the underside apart.

## Vanilla and painted faces

- **The hen is vanilla's chicken at 5x.** chicken_temperate.png goes on at 5 pixels per skin texel:
  - the head, exact;
  - the bill, its upper half on `beak` and its lower half on `jaw`, so the crow opens vanilla's own bill;
  - the wattle;
  - the body, turned on its side as `AdultChickenModel` turns it, centred on both crossed boxes of the softened body;
  - the wings' sides.
- **The Rider's head** is zombie.png's head box at one pixel per texel, as in the first attempt.
- **The rooster's face is painted on the head box's sides:**
  - the bare red face round the eye;
  - the eye;
  - the white earlobe below and behind it.

  It's taken from the rooster anatomy references and placed in head units, so session 5 only refines it.
- **The hollow** has the same face on its feathered left half. The bare right half is the skull with a dark socket
  behind the glowing eye.

## Material zones and the value check

The zones are session 2's flat colours. Three were changed so that neighbouring zones differ enough in value (12 points
of CIE L* at least):
- **The rib cavity is near-black** (8, 4, 12), so the hole reads darker than the black feathers.
- **The black feathers are a touch lighter,** (36, 34, 48) and (70, 66, 86), so the two blacks stay apart and form
  shows in game light.
- **The hollow's comb is brighter** (190, 60, 110), so it stands off the dark head.

No neighbouring pair is too close now.

## On the server

- **BetterModel 3.5 on server b built all six textured rigs with no errors:**
  - one item model per bone as before (rooster 48, hollow 47, hen 12, Rider 10, eggs 1 and 4);
  - each atlas in the build.
- The server was stopped afterwards. These `_rig` files replace session 3's.
- Remove them before any pack build from server b.

## For session 5

- **Cut the feather planes' points and ragged edges** into the alpha:
  - the hackle cape, the saddle, the tail fan, the sickles and lesser sickles, the primaries and secondaries;
  - the hollow's torn feathers.
- **Paint feather clusters that follow the form,** not stripes. Ramps shift in hue: gold to orange in the mane,
  bottle green to teal in the sickles. There's no noise.
- **The hen keeps vanilla's pixels on its vanilla parts.** Its added parts (ruff, tail tuft, primaries, legs) are
  painted in vanilla's 5x5 pixel grid, so they match.
- **The bones** get joints and shading; the cavity gets the violet fire's light on the ribs' inner faces.
