# Gallus, session 4: UV and material zones

Made by `python tools/art/bosses/gallus_s4.py <client folder> [--server]`, on the session 3 rigs. The look is unchanged.

**What's here:**
- **Sheets, colour and grey:** [hen/sheet.png](hen/sheet.png) (with the Rider seated),
  [rider/sheet.png](rider/sheet.png), [rooster/sheet.png](rooster/sheet.png), [hollow/sheet.png](hollow/sheet.png),
  [eggs/sheet.png](eggs/sheet.png). Each has front, side, back, a hero view with a player for scale, a view from
  where a player stands, and a close-up of the head.
- **Atlases:** one per model, each with a grey copy: `occultech_gallus_*_rig.png`.
- **Textured review rigs:** the six `occultech_gallus_*_rig.bbmodel` files, with session 3's clips. They replace the
  flat-colour rigs on server b.

## The atlases

One texel per model unit, every face whole texels, no half-clear texels.

| Model | Atlas | Islands | Vanilla islands | Fill |
|---|---|---|---|---|
| the hen | 256 x 256 | 373 | 33 | 64% |
| the Rider | 128 x 128 | 165 | 6 | 47% |
| the rooster | 256 x 256 | 478 | 0 | 65% |
| the hollow | 256 x 256 | 649 | 0 | 61% |
| the egg | 64 x 64 | 36 | 0 | 43% |
| the Hollow Egg | 64 x 128 | 60 | 0 | 54% |

Every face has its own island, so session 5 can paint each one on its own.

**The hollow was reworked on 2026-11-28** (session 2's notes have the details): the front is all feathers, the ribs
arc over the fire inside a torn hole in the right flank, both wings have the same span, the mane is full with a gap
of vertebrae, and the legs trail back. Sessions 2 to 4 were rerun on it.

## Vanilla pixels

**The hen is vanilla's chicken at 5x,** so `chicken_temperate.png` goes on at 5 pixels per skin texel, still one texel
per unit:
- the head, with vanilla's eyes;
- the bill, split into its upper and lower halves so it can open;
- the wattle;
- the body box;
- the wing's outer faces.

Vanilla's body box lies on its side (`AdultChickenModel` turns it 90 degrees), so its top shows on the chest, its
south on the back and its north on the belly. The added detail (flank rows, ruff, tail tiers, tack) is flat zones for
session 5 to paint.

**The Rider's head is 8 units,** so `zombie.png`'s head box goes on at one pixel per texel: vanilla's zombie face
under the open helmet.

The layouts were read from the 26.2 client (`AdultChickenModel`):
- head: 0,0, 4 x 6 x 3;
- beak: 14,0, 4 x 2 x 2;
- `red_thing` (the wattle): 14,4, 2 x 2 x 2;
- body: 0,9, 6 x 8 x 6, rotated about x;
- wings: 24,13, 1 x 4 x 6.

## Zones

| Zone | Where | Value (L*) |
|---|---|---|
| feather / feather3 / feather2 | the hen's white, its lighter detail rows, its shaded rows and primaries | 93 / 85 / 78 |
| beak / leg / wattle / comb | vanilla's yellow bill and legs, the red wattle and comb | 74 / 70 / 44 / 41 |
| cloth / leather / leather_dk | the violet saddle cloth, the saddle, the dark straps and cantle | 19 / 34 / 20 |
| bind / sigil (glow) | the binding round the neck and its seal | 57 / 60 |
| redbrown / hackle_gold / sickle / gilt | the rooster's back and wings, the gold mane and shoulders, the bottle-green breast and sickles, the gilt sickle tips | 38 / 68 / 21 / 71 |
| black_f / black_f2 / comb_dark | the hollow's blue-black feathers, the lighter ragged ones, its dark crimson comb | 11 / 25 / 39 |
| bone / bone_dark / bone_black | the bare ribs, skull and wing bones, the darker radius and toes, the black beak | 86 / 66 / 23 |
| voidglow / void_core (glow) | the eyes, the lit comb on the hollow, the fire in the ribcage | 55 / 43 |
| zskin / zshirt / zpants / iron / plume | the Rider: vanilla's zombie colours, steel, the red plume | 49 / 59 / 29 / 66 / 42 |
| egg_white / egg_void | the plain egg (tinted per kind in game), the Hollow Egg | 93 / 9 |

- **The value check now passes:** no two neighbouring zones are within 12 L* of each other.
  - To get there, the rooster's red-brown went lighter and its green darker, the hollow's ragged feathers went
    lighter, its comb brighter, and the hen's saddle cloth darker.
- **The glows read by hue and full-bright light, not value:** the binding, the seal, the violet fire and eyes.
- **The Hollow Egg's face** is one flat colour per boss for now (the Elder of Ash's shows here). Session 5 paints the
  faces.

## On the server

On server b, BetterModel reloaded with the textured rigs (56 models, no errors). The in-game pixel size is yours to
check:

```
/bm test occultech_gallus_hen_rig idle
```

**Before b's `build.zip` is used for a pack,** take the six `_rig` files out of b's models folder again.

## For session 5

Paint every flat zone with hue-shifted ramps, form shading, clusters and wear:
- the hen's detail rows painted in vanilla's style, so they sit with its pixels;
- the rooster's mane as layered feather tips;
- the hollow's torn feather edges and old bone;
- the egg's speckle;
- the three boss faces on the Hollow Egg.
