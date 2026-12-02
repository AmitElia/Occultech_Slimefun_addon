# Christmas set, F1: the style lock

Made by `python tools/art/xmas/f1_style.py` (from the repository root), now in its third round after the user's notes. Three hero pieces, modelled and painted at
vanilla density (16 texels a block), in a little vanilla room: an oak plank floor, a spruce plank wall and a
bookshelf, using the real 26.2 block textures from the client jar. The room is there to judge the set beside vanilla.

- **Sheet:** [sheet.png](sheet.png): the room, the room from a standing player's eye, the three close-ups; then the
  same in grey for the value check.
- **Big views:** [colour/room_eye.png](colour/room_eye.png), [colour/room.png](colour/room.png).

## The three pieces (round 3)

| Piece | Size (blocks, w x h x d) | What it is |
|---|---|---|
| **Armchair** | 1.04 x 1.56 x 0.97 | A red velvet wingback. The back and seat are in diamond tufting (puffs, creases, antique gold buttons). The back's top is flush, with nothing sticking out at the sides, and edged in gold piping like the wing tops. A holly sprig (two leaves, three berries) sits on the back. Gold rosettes on the arm ends; a red-and-green tartan cushion resting on the seat and leaning flat against the back; a dark wood rail and legs. |
| **Present** | 0.88 x 0.91 x 0.88 | A red box printed with embossed stars (a lit star with a shadow below-right), a raised four-texel gold ribbon with a lit centre that shades the paper beside it, a lid whose shadow falls on the box, lit and shaded vertical edges, and fold creases at the ends. A two-loop bow. |
| **Tree** | 2.12 x 2.89 x 2.12 | Nine overlapping tiers in a cone, turned 0 and 45 degrees in turn. Leaves like vanilla's: needle clumps lit top-left, with scattered see-through holes (alpha cut-out) and a ragged hem and side edges. A darker leafy core inside each tier shows through the holes, so they read as depth. Shaded baubles along each hem, light strings swagging between bulbs, a gold star and a wooden tub. |

## The user's notes on round two, and what changed

The user disliked the white fur crest and wanted the chair's top without the parts sticking out at the sides. They
liked the gold piping and the rosettes, liked the tartan cushion's idea but not its placement, wanted the tree more
leaf-like with see-through holes like vanilla leaves, and wanted more texture depth on the present.

- **Chair:**
  - the fur crest is gone;
  - the back's top is flush, gold-piped, with the holly on the back;
  - the cushion is placed by calculation: its lowest corner rests on the seat and its back lies against the chair's
    back (turned 22.5 degrees about x).
- **Tree:**
  - cut-out holes scattered like vanilla leaves (fully clear texels, which item models draw as cut-out);
  - a ragged hem and ragged side edges;
  - a leafy core set 3 texels inside each tier, in its own bone so its faces aren't culled as buried.
  - The first core sat only 1.5 texels inside, and the holes just looked like dark pixels.
- **Present:**
  - depth from the raised ribbon's shadow, embossed stars, per-face light, lit and shaded edges and end folds;
  - the ribbon and stars now sit on whole texels in world space, and the lid is 14 wide, so box and lid line up.
  - A rounding wobble had left a stray gold notch beside the ribbon.

## The user's notes on round one, and what changed

The user liked the tree and the present. They asked for a taller, more festive back on the armchair, and for all three
textures to be more refined and detailed with depth, the tree especially more leaf-like.

- **Armchair:**
  - The back grew from 1.26 to 1.83 blocks, still inside Nexo's 2-block model limit.
  - It became a wingback, with the fur crest, holly, gold and the tartan cushion.
- **Textures, all three:**
  - velvet nap and real tufting with puffs and creases;
  - flowing wood grain with knots and end-grain rings;
  - printed gift paper, a shaded ribbon and the lid's shadow;
  - fluffy fur;
  - a lit midrib on the holly.
- **Tree:**
  - needle clumps instead of flat green;
  - shaded baubles;
  - one light string per tier.

## What went wrong on the way

- **Round one's tree** was too wide and too busy: confetti lights. It became a slimmer cone with even decorations.
- **On the turned tiers** a garland row lit a whole edge. Decorations are now spaced along each face's own width (x +
  z is constant along a 45 degree face).
- **The first wingback had white fur strips down its wing fronts.** They read as white columns, so the fur went to
  the crest only and the wings got thin gold piping.
- **A snowflake cushion read as a medical cross,** so it became tartan.
- **Chevron needles read as pixel noise;** 3 x 3 clumps lit top-left read as foliage.
- **The tufting buttons never appeared at first.** Texel centres sit on half units, so a + b and a - b never both
  met the button grid. The pattern now snaps to whole texels.

## For the next sessions

- **The model limits (Nexo item models):**
  - the tree, 2.9 blocks tall, is built at half size and scaled x2 by its display, keeping 16 texels a block;
  - every turn is a single axis in 22.5 degree steps. All three pieces already follow that.
- **The tree's lights twinkle** in F3, as an animated texture (`.mcmeta`).
- **F2** makes the green and wood versions of the armchair and the rest of the seating and tables.
- **Not yet built:** Nexo files (item models and furniture configs) and an in-game look. F7 and F8 need a Nexo test
  server (Folia-safe for ANO's Canvas).
