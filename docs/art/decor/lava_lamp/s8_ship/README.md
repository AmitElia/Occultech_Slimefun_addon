# Lava lamp, session 8: shipped in Occultech

The lamp is an Occultech block (2026-11-23). It needs BetterModel; it doesn't use MythicMobs or Nexo.

**In-game shots** (real 26.2 client on server b, survival):

| Shot | What it shows |
|---|---|
| [ingame_placed_off.png](ingame_placed_off.png) | placed, then switched off; the lamp icon in the hotbar |
| [ingame_switched_on.png](ingame_switched_on.png) | switched on again |
| [ingame_after_chunk_reload.png](ingame_after_chunk_reload.png) | a classic and a soul lamp at night, after their chunk unloaded and loaded again |
| [ingame_after_restart.png](ingame_after_restart.png) | the same two lamps after a server restart |
| [ingame_motion_2s.png](ingame_motion_2s.png) | 12 frames over 2 s: the wax moving continuously |

Item icons: [icons_sheet.png](icons_sheet.png).

## How it works

- **The item** is a barrier carrying the colourway in its persistent data, named "Lava Lamp (Classic)" and so on.
  - The resource pack gives it a 16×16 lamp icon (`occultech:lava_lamp_<colourway>`). Without the pack it shows as a
    barrier.
  - Get it with `/occultech lamp give <player> <colourway|all> [amount]`, an admin command only (no recipe).
  - `/occultech lamp list` counts the lamps in loaded chunks.
- **Placing** is ordinary block placement: it works in survival, and protection plugins see a normal
  BlockPlaceEvent. The barrier gives the lamp its collision. Occultech then:
  - draws the lamp's BetterModel model at the block as a prop (packets only, no entity, nothing saved by BetterModel);
  - starts the `idle` wax loop;
  - lights the glass from inside (`brightness` on the glass bone);
  - puts a level-12 light block in the air above the lamp.
- **Right-click** switches it on or off. Off swaps to the `_off` model (wax settled, not glowing) and takes the light
  away. Sneak + right-click places a block against it as usual.
- **Hitting it** picks it up and gives the item back. Before that, Occultech asks protection plugins with a
  BlockBreakEvent and stops if one says no. A creative player breaking the barrier also removes the lamp, without
  dropping the item.
- **Saving:** a chunk keeps its lamps in its persistent data (`occultech:lava_lamps`: `x,y,z,colourway,on`). The
  models are drawn when the chunk loads and dropped when it unloads. A lamp whose barrier was removed some other way
  (WorldEdit, `/setblock`) is forgotten, along with its light.
- **Threads:** every lamp's once-a-second refresh runs on Paper's region scheduler for its block. It shows the model
  to players who came near and checks the barrier is still there. On Paper, chunk events arrive on the main thread;
  on Folia, on the region's thread. So this code is Folia-safe in itself, but Occultech as a whole isn't yet
  (it uses the global scheduler throughout).

**Code:**
- `decor/LavaLamps` (Bukkit-only; the model comes in through a `Prop` factory, `BetterModelVisuals::prop`);
- `decor/LampRecords` (pure, unit-tested);
- the command in `debug/OccultechCommand`;
- the self-test's `lavaLamp` check.

## Built

`python tools/art/decor/lava_lamp_ship.py` writes:
- **14 models** in `src/main/models`:
  - `occultech_lava_lamp_<colourway>`: on, with the wax loop;
  - `occultech_lava_lamp_<colourway>_off`: off, its wax bones not tagged `glow_`;
  - no hitbox bone, since the barrier is what players click.
- **7 icons.**

`MythicPackInstaller` installs the models into BetterModel. `tools/art/build_pack.py` packs the icons and BetterModel's
build. On a lamp, 8 displays are drawn (one per bone).

## Checked (2026-11-23)

- **In game:**
  - survival placement, switching off and on, the light following the switch, and picking up (the item comes back);
  - the lamps came back after a chunk reload and after a server restart;
  - the wax moves continuously, and the glass stays lit for a player who comes back at night.
- **Unit tests:** pass, including `LampRecordsTest`.
- **Self-test on server b:** 593 passed, 0 failed, including the new lava lamp checks. One existing check had to
  change: it compared the pack's item-model count with Slimefun items only, and the lamps are now in the pack too.

## Notes

- **The light does most of the glowing.** The light block above sits right next to the glass, so the glass looks
  lit even without the brightness override. The override matters where the light can't go (a block above the lamp).
- **Server b:**
  - The test rigs (`lava_lamp_*`), the GT and racer models and the `LavaLampTest` Mythic pack are parked, not
    deleted. They're in `run-mythic-b/plugins/BetterModel/models-parked` and `MythicMobs/Packs-parked`.
  - b's BetterModel folder now holds exactly Occultech's models, and `occultech-pack.zip` was rebuilt from b's build.
- **Not done:**
  - the pack isn't published;
  - `run/` doesn't have the new jar;
  - nothing is committed.
