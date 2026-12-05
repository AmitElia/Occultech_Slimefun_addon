"""Christmas set: crafting recipes for every piece, written as Nexo recipe files (recipes/shaped/, recipes/shapeless/).

Design rules:
- vanilla ingredients only, cheap enough for decoration, and each recipe draws the piece (a chair's back, seat and
  legs; a tree with its star on top);
- colours come from the obvious block or dye: red / green wool for velvet, red / green carpet for runners and doilies;
- variants that only differ by facing (garland ends and corners, left / right) turn into each other on their own in the
  grid, and a lit garland piece is its plain piece plus glowstone dust;
- presents: wrap a red one (red dye, gold-nugget ribbon) in the shape you want, then re-dye it: the red present plus
  the paper colour's dye plus the ribbon's (dye or nugget). A small present on a cube present makes the stacked one.
- none of them clash with a vanilla recipe.

Imported by f7_nexo.py, which writes the files next to the items. Run on its own to print the recipe sheet:
python tools/art/xmas/f8_recipes.py
"""

M = "minecraft_type"
SHAPED = {}       # id -> (shape rows, {letter: material or nexo id}, amount)
SHAPELESS = {}    # recipe key -> (result id, [(material or nexo id, count)], amount)


def shaped(result, rows, keys, amount=1):
    SHAPED[result] = (rows, keys, amount)


def shapeless(key, result, ingredients, amount=1):
    SHAPELESS[key] = (result, ingredients, amount)


for v in ("red", "green"):
    W, C = f"{v.upper()}_WOOL", f"{v.upper()}_CARPET"
    shaped(f"xmas_armchair_{v}", ["WGW", "WWW", "S S"], {"W": W, "G": "GOLD_NUGGET", "S": "STICK"})
    shaped(f"xmas_ottoman_{v}", ["WWW", "S S"], {"W": W, "S": "STICK"})
    shaped(f"xmas_side_table_{v}", ["C", "L", "S"], {"C": C, "L": "SPRUCE_SLAB", "S": "STICK"})
    shaped(f"xmas_coffee_table_{v}", ["CCC", "LLL"], {"C": C, "L": "SPRUCE_SLAB"})
    shaped(f"xmas_dining_table_{v}", ["CCC", "LLL", "S S"], {"C": C, "L": "SPRUCE_SLAB", "S": "STICK"})

shaped("xmas_tree", [" G ", "LBL", "LPL"],
       {"G": "GOLD_INGOT", "L": "SPRUCE_LEAVES", "B": "GLOWSTONE_DUST", "P": "FLOWER_POT"})
shaped("xmas_garland", ["LSL"], {"L": "SPRUCE_LEAVES", "S": "STRING"}, amount=3)
shaped("xmas_wreath", ["LLL", "L L", "LRL"], {"L": "SPRUCE_LEAVES", "R": "RED_WOOL"})
shaped("xmas_string_lights", ["SBS"], {"S": "STRING", "B": "GLOWSTONE_DUST"}, amount=2)
shaped("xmas_snowman", [" K ", "SNS", " N "], {"K": "BLACK_WOOL", "S": "STICK", "N": "SNOW_BLOCK"})
shaped("xmas_candy_cane", ["SR", "R ", "S "], {"S": "SUGAR", "R": "RED_DYE"}, amount=2)
shaped("xmas_icicles", ["WWW", "I I"], {"W": "SNOW", "I": "ICE"}, amount=3)
shaped("xmas_stocking", [" W", " R", "RR"], {"W": "WHITE_WOOL", "R": "RED_WOOL"})
shaped("xmas_sleigh", ["RGR", "RVR", "GGG"], {"R": "RED_CONCRETE", "G": "GOLD_INGOT", "V": "GREEN_WOOL"})
for who in ("500am",):                    # custom trees (f11_tree_head): the tree with any player head on top
    shapeless(f"xmas_tree_{who.lower()}", f"xmas_tree_{who.lower()}", [("xmas_tree", 1), ("PLAYER_HEAD", 1)])
shapeless("xmas_snow_cubes", "xmas_snow_cubes", [("SNOWBALL", 3)])

# garland: ends (a bow of red carpet: Nexo drops garland + red wool or red dye) and inside corners, left and right turn into each other; lit = plain + glowstone
shapeless("xmas_garland_end_left_bow", "xmas_garland_end_left", [("xmas_garland", 1), ("RED_CARPET", 1)])
shapeless("xmas_garland_corner_right", "xmas_garland_corner_right", [("xmas_garland", 2)])
for a, b in (("end_left", "end_right"), ("end_right", "end_left"), ("corner_right", "corner_left"),
             ("corner_left", "corner_right")):
    for lit in ("", "_lit"):
        shapeless(f"xmas_garland_{b}{lit}_from_{a}", f"xmas_garland_{b}{lit}", [(f"xmas_garland_{a}{lit}", 1)])
for piece in ("", "_end_left", "_end_right", "_corner_left", "_corner_right"):
    shapeless(f"xmas_garland{piece}_lit", f"xmas_garland{piece}_lit",
              [(f"xmas_garland{piece}", 1), ("GLOWSTONE_DUST", 1)])

# presents: the red one (red dye, a gold-nugget ribbon) wrapped in its shape, then re-dyed
WRAP = {"flat": ["PG", "RP"], "long": ["PGP", "PRP"], "cube": ["PGP", "PRP", "PPP"], "tall": ["PG", "PR", "PP"]}
for shape, rows in WRAP.items():
    shaped(f"xmas_present_{shape}_red", rows, {"P": "PAPER", "G": "GOLD_NUGGET", "R": "RED_DYE"})
SCHEMES = {"green": ("GREEN_DYE", "RED_DYE"), "blue": ("BLUE_DYE", "IRON_NUGGET"), "white": ("WHITE_DYE", "RED_DYE"),
           "gold": ("YELLOW_DYE", "GREEN_DYE"), "purple": ("PURPLE_DYE", "GOLD_NUGGET")}
for scheme in ("red",) + tuple(SCHEMES):
    shapeless(f"xmas_present_stacked_{scheme}", f"xmas_present_stacked_{scheme}",
              [(f"xmas_present_cube_{scheme}", 1), (f"xmas_present_flat_{scheme}", 1)])
for shape in ("flat", "long", "cube", "tall", "stacked"):
    for scheme, (paper, ribbon) in SCHEMES.items():
        shapeless(f"xmas_present_{shape}_{scheme}_dyed", f"xmas_present_{shape}_{scheme}",
                  [(f"xmas_present_{shape}_red", 1), (paper, 1), (ribbon, 1)])


# Nexo 1.29 never crafts the garland-end recipe from the main shapeless file (tested: the same recipe crafts from a
# file of its own), so it gets one.
OWN_FILE = {"xmas_garland_end_left_bow"}


def ingredient(x):
    return {"nexo_item": x} if x.startswith("xmas_") else {M: x}


def yaml_lines(d, indent=0):
    out = []
    for k, v in d.items():
        pad = "  " * indent
        if isinstance(v, dict):
            out.append(f"{pad}{k}:")
            out += yaml_lines(v, indent + 1)
        elif isinstance(v, list):
            out.append(f"{pad}{k}:")
            out += [f'{pad}  - "{x}"' for x in v]
        else:
            out.append(f"{pad}{k}: {v}")
    return out


def files():
    """{relative path: text} for the Nexo folder."""
    head = "# Christmas furniture recipes. Generated by tools/art/xmas/f8_recipes.py.\n"
    shaped_doc, shapeless_doc, own_doc = [], [], []
    for result, (rows, keys, amount) in SHAPED.items():
        shaped_doc += yaml_lines({result: {"result": {"nexo_item": result, "amount": amount}, "group": "christmas_furniture",
                                           "shape": rows, "ingredients": {k: ingredient(x) for k, x in keys.items()}}})
        shaped_doc.append("")
    for key, (result, parts, amount) in SHAPELESS.items():
        ings = {}
        for x, n in parts:                 # one letter per item: Nexo's `amount` means a stack in one slot
            for _ in range(n):
                ings[chr(65 + len(ings))] = ingredient(x)
        doc = own_doc if key in OWN_FILE else shapeless_doc
        doc += yaml_lines({key: {"result": {"nexo_item": result, "amount": amount}, "group": "christmas_furniture",
                                 "ingredients": ings}})
        doc.append("")
    return {"recipes/shaped/christmas_furniture.yml": head + "\n".join(shaped_doc),
            "recipes/shapeless/christmas_furniture.yml": head + "\n".join(shapeless_doc),
            "recipes/shapeless/christmas_furniture_ends.yml": head + "\n".join(own_doc)}


def craftable():
    return {r for r in SHAPED} | {r for r, _, _ in SHAPELESS.values()}


if __name__ == "__main__":
    for result, (rows, keys, amount) in SHAPED.items():
        print(f"{result} x{amount}: {' / '.join(rows)}   {keys}")
    for key, (result, parts, amount) in SHAPELESS.items():
        print(f"{result} x{amount} (shapeless): {parts}")
    print(len(craftable()), "pieces craftable,", len(SHAPED) + len(SHAPELESS), "recipes")
