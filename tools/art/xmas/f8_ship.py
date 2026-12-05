"""Christmas set, F8: packages F7's Nexo folder for the server (plan: docs/art/furniture/christmas/plan.md).

Writes dist/christmas-furniture-nexo.zip:
- Nexo/items/christmas_furniture.yml and Nexo/pack/assets/christmas_furniture/... (copy into plugins/Nexo/);
- README.txt: install, use and the item list.
Run from the repository root after tools/art/xmas/f7_nexo.py: python tools/art/xmas/f8_ship.py
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f7_nexo as f7  # noqa: E402

DIST = ROOT / "dist" / "christmas-furniture-nexo.zip"
GROUPS = [
    ("Seating and tables (red, green)", lambda i: i.startswith(("xmas_armchair", "xmas_ottoman", "xmas_side", "xmas_coffee",
                                                                 "xmas_dining"))),
    ("Tree and greenery", lambda i: i.startswith(("xmas_tree", "xmas_garland", "xmas_wreath", "xmas_string"))),
    ("Winter", lambda i: i.startswith(("xmas_snow", "xmas_candy", "xmas_icicles", "xmas_stocking"))),
    ("Sleigh", lambda i: i == "xmas_sleigh"),
    ("Presents (cube, flat, long, tall, stacked x red, green, blue, white, gold, purple)",
     lambda i: i.startswith("xmas_present")),
]

README = """Christmas furniture (Nexo; tested on Nexo 1.29.1, Canvas/Folia and Paper 26.2)

59 furniture pieces: velvet armchairs and ottomans, tables with runners, a twinkling tree, garlands, a wreath,
string lights, a snowman, a candy cane, an icicle snow cap, a stocking, a two-seat sleigh and 30 presents.

Install: copy the Nexo folder over plugins/Nexo/ (it only adds files):
  plugins/Nexo/items/christmas_furniture.yml
  plugins/Nexo/pack/assets/christmas_furniture/models/item/*.json
  plugins/Nexo/pack/assets/christmas_furniture/textures/item/*.png (+ .mcmeta for the animated ones)
  plugins/Nexo/recipes/shaped/christmas_furniture.yml and plugins/Nexo/recipes/shapeless/christmas_furniture*.yml (crafting)
  plugins/Nexo/glyphs/christmas_furniture.yml and pack/assets/christmas_furniture/textures/gui/ (the present screens)
then run /nexo reload all (reloads the items and recipes, rebuilds and sends the resource pack).

Crafting: every piece has a crafting-table recipe from vanilla materials (velvet = wool, runners = carpet, a gold
star on the tree...). Garland: 3 from leaves-string-leaves; add glowstone dust to light any garland piece; a garland
and red carpet make an end, two garlands a corner; an end or corner on its own in the grid flips left / right. Presents:
wrap a red one (paper, red dye, gold-nugget ribbon) in its shape, then re-dye it with the paper colour's dye and the
ribbon's; a small (flat) present and a cube present of one colour make the stacked one.

Give:  /nexo give <item> <amount> <player>     e.g. /nexo give xmas_tree 1 Steve
       or take them from /nexo inventory.

Use:
  Place: right-click a floor (or, for wall pieces, a wall). Pieces face the player who places them.
  Sit: right-click an armchair, an ottoman or the sleigh (two seats: click near the front or the back). Sneak to get up.
  Lights: the tree, the lit garlands and the string lights light up when placed. Right-click switches the tree's off and
  on; lit garlands and string lights stay on (a right-click on them has to stay free for chaining, see below).
  Presents: right-click opens a present: 9 slots on a Christmas screen. Like a shulker box it keeps what's inside when
  you break it: fill one and give it away.
  Turn: sneak + right-click turns a piece a quarter turn.
  Pick up: break it; you get the item back.
  The icicle snow cap goes on top of a block (a ledge, a roof edge) and hangs over its front.
  Garland tiles along a wall: straights in the middle, a left end and a right end (bows on the outside), and a left or
  right corner piece for an inside corner (named by which side the side wall is on, facing the wall). Plain or lit.
  In the air: garlands and string lights have a solid (invisible) hitbox, so they can carry on past the end of a wall.
  Stand in front of the gap, facing the same way as the wall, and right-click the side edge of the last piece. Clicking
  its front puts the new piece a block out from the wall. String lights only chain to your right (each set hangs to
  the right of the block you place it on).

Items ({count}):
{items}
"""


def main():
    ids = [spec["id"] for spec in f7.ITEMS]
    lines = []
    for title, pick in GROUPS:
        group = [i for i in ids if pick(i)]
        lines.append(f"  {title}:")
        for k in range(0, len(group), 4):
            lines.append("    " + ", ".join(group[k:k + 4]))
    assert sum(1 for i in ids for _, pick in GROUPS if pick(i)) == len(ids), "an item is in no group or in two"
    DIST.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(DIST, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(f7.NEXO.rglob("*")):
            if p.is_file():
                z.write(p, "Nexo/" + p.relative_to(f7.NEXO).as_posix())
        z.writestr("README.txt", README.format(count=len(ids), items="\n".join(lines)))
    print(DIST, len(zipfile.ZipFile(DIST).namelist()), "files", round(DIST.stat().st_size / 1024), "KB")


if __name__ == "__main__":
    main()
