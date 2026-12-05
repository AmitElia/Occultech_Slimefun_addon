# Christmas set: custom tree with a player's head (500am)

`xmas_tree_500am`, "500am's Christmas Tree": the shipped Christmas tree with 500am's head on top instead of the star.
Made by `tools/art/xmas/f11_tree_head.py` (the builder; exported with the rest by `f7_nexo.py`).

- **The head:** a 6-texel cube (a real head is 8, so it reads as a small head on the tip), sunk half a texel into the
  tip, with the skin's hat layer around it at 9/8 size as Minecraft draws it. Every face shows the skin's whole
  8 x 8 face, so nothing of the skin is lost at the smaller size. The face looks the same way as the tree's front.
- **The skin is baked in:** it's painted into the item's texture when the pack is built. If 500am changes skin, refetch
  and rebuild: `python tools/art/xmas/f11_tree_head.py fetch 500am`, then `f7_nexo.py` and `f8_ship.py`. The skin file
  is kept in `references/skins/` (gitignored), not in the repository.
- **Everything else is the tree's:** lights (the twinkling bulbs, a light block at the top), hitbox, scale, placing.
- **Recipe:** the Christmas tree plus any player head, shapeless.
- **More trees:** add a name to `HEADS` in f11_tree_head.py (and to the recipe loop in f8_recipes.py), fetch the skin,
  rebuild.

Review renders of the exported model, made by `python tools/art/xmas/f11_tree_head.py review 500am`:
[tree](tree.png) (beside the plain tree), [head_front](head_front.png), [head_back](head_back.png).

Approved by the user from the renders (2026-12-05), head size as is.

Checked on the Canvas + Nexo 1.29.1 test server: the pack builds with no warnings, the item exists (`/nexo give`), and
the recipe crafts it in a crafter. Not yet seen in a game client.
