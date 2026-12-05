# Gallus restart, session 5: texture painting

Made by `python tools/art/bosses/gallus_r5.py <client folder> [--server]`. It paints the approved session 4 layout
([../s4_uv](../s4_uv/README.md)): the same islands, one atlas per model.

**Sheets:** [hen with the Rider](sheet_hen.png), [rooster](sheet_rooster.png), [hollow](sheet_hollow.png),
[eggs](sheet_eggs.png). Each bird has a hero view, a view from about 10 blocks, the back, the side, eye level and a
head close-up. The rooster also has its tail up close, and the hollow its ribs and a view from below.
**Atlases:** `*_rig.png`. **Rigs:** `*_rig.bbmodel`, also on server b.

## How it's painted

The brief's rules:
- ramps shift in hue, from a cool dark through the zone's colour to a warm light;
- form only, since the game shades each face by its direction;
- ambient occlusion baked from the real geometry;
- every texel fully clear or fully opaque;
- no noise, no banding, no rows along box edges, which was the first attempt's fault.

### Feather planes: cut to shape

- **Every feather knows its own shape.** The rig records where it starts, which way it runs, how long and how wide it
  is. The painter cuts its outline into the alpha from that:
  - the body narrows into the tip, and the tip comes to a point;
  - the sickles taper segment by segment and end in a point;
  - the snapped sickles on the hollow end in a broken edge.
- **Each feather is shaded the same way:**
  - a lit shaft down the middle;
  - darker vane edges;
  - darker at the base, lighter toward the end;
  - one or two splits in the vane, at random.
- **On the hollow the edges are ragged:** runs of the edge are bitten away, and the splits open into gaps.
- **On the hen the cut steps every 5 texels along the feather,** so it sits on vanilla's 5x grid.

### Body feathers: clusters that follow the form

- **They're laid in world space along the way feathers lie:**
  - back and down the body;
  - down the neck and the thighs;
  - back along the wing.

  So they run on across faces instead of restarting at every box edge.
- **Each cluster is one feather tip:** a crescent of shadow under it and a lit fleck high on it.
- **Only about half the cells hold one,** so there are no rows. The mane's cells are long streaks with a lit shaft and
  a pale point.

### Per bird

- **The rooster** is a red junglefowl:
  - a red-brown back and wings, and a green-black breast and belly (painted onto the lower front of the one body
    egg);
  - a gold mane whose hackles are darker at the base;
  - bottle-green sickles going teal along the shaft, with gilt points;
  - yellow legs with staggered scales, each with a dark lower edge and a lit top;
  - the face from session 4, with a catchlight in the eye.
- **The hollow:**
  - blue-black feathers with a cold violet sheen;
  - old bone, with the ribs' inner faces lit violet by the fire;
  - a near-black cavity;
  - the half skull's socket behind the glowing eye.
- **The hen keeps vanilla's chicken pixels untouched.** Its added parts are painted in vanilla's manner (5x5 pixels,
  mostly white, a few soft greys, a lit top row), as in the first attempt.
- **The Rider** is unchanged, painted as in the first attempt.
- **The eggs:**
  - The plain egg takes clustered speckles and is tinted per kind in game.
  - The Hollow Egg has one continuous jagged violet crack up the front with a short branch. The first pass drew one
    crack per section, and they read as stripes.
  - Its three faces are the first attempt's: the Elder of Ash's ember eyes and mouth, the Archevoker's eye in a gilded
    palm, the Drowned Elder's one cyan eye.

## On the server

- **BetterModel 3.5 on server b built the painted rigs with no errors:**
  - one item model per bone (rooster 48, hollow 47, hen 12, Rider 10, eggs 1 and 4);
  - the rooster's atlas in the build matches this folder's byte for byte.
- **The Hollow Egg's crack was repainted after that load.** Its rig is copied to server b, but the server hasn't
  loaded it yet. Nothing else changed.
- **Before any pack build from server b,** remove the six `_rig` files.
- **For a look in game:**

  ```
  /bm test occultech_gallus_rooster_rig idle
  /bm test occultech_gallus_hollow_rig glide
  ```

## For session 6

Variants and readability:
- the comb teeth lit, one per crow;
- the egg tints per kind (gold, shell, down);
- the hollow's glow states;
- a check of the three phases side by side at fight distance.
