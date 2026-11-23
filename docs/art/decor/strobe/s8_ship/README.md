# Strobe, session 8: shipped in Occultech

The strobe light is an Occultech block (2026-11-23), built like the lava lamp. It needs BetterModel; it doesn't use
MythicMobs or Nexo.

**In-game shots** (real 26.2 client on server b, survival, night):

| Shot | What it shows |
|---|---|
| [ingame_placed_floor.png](ingame_placed_floor.png) | a red strobe just placed on the floor; the hotbar shows the red, cyan and party icons |
| [ingame_placed_hung.png](ingame_placed_hung.png) | a cyan strobe placed against the underside of the ceiling: it hangs, its beam sweeping the floor |
| [ingame_programs_cycle.png](ingame_programs_cycle.png) | right-click through every program, its name in the action bar: circle, figure eight, scan, ballyhoo, drift, strobe flash, off, sweep |
| [ingame_flash.png](ingame_flash.png) | the strobe flash: the beam straight up, blinking (lens lit, then dark) |
| [ingame_party.png](ingame_party.png) | the party light stepping through its colours |
| [ingame_after_reshow.png](ingame_after_reshow.png) | after walking far away and back: off is still dark, the colours are still on |
| [ingame_restart_and_pickup.png](ingame_restart_and_pickup.png) | after a server restart (left); picking up the red strobe in survival (right: item back, block and light gone) |

Item icons: [icons_sheet.png](icons_sheet.png).

## How it plays

- **The items:** one per light: white, red, orange, amber, green, cyan, blue, violet, pink and party, named
  "Strobe Light (Red)" and so on.
  - Each is a barrier carrying its light in its persistent data. The resource pack gives it a 16x16 icon of the
    moving head with its light colour (`occultech:strobe_<light>`).
  - Get them with `/occultech strobe give <player> <light|all> [amount]` (admin only, no recipe).
  - `/occultech strobe list` counts the strobes in loaded chunks.
- **Placing** is ordinary block placement, so protection plugins see a normal BlockPlaceEvent.
  - Placed against the underside of a block, it hangs from the ceiling (the hung model). Anywhere else it stands
    on the floor.
  - The barrier gives it collision.
  - A level-10 light block sits on its open side: above it on a floor, below it when hung.
- **Right-click** steps through the programs: sweep (the first), circle, figure eight, scan, ballyhoo, drift,
  strobe flash, off, then sweep again. The action bar names each one. Sneak + right-click places a block against it
  as usual.
- **The beam always faces away from the surface the strobe is on**, as the user asked. The motion is session 7's
  clips, and the hung model plays the same ones.
- **Strobe flash** holds the head straight up and blinks the beam and lens: 3 ticks lit, 4 dark, which is 2.9
  flashes a second (under the usual 3-a-second limit).
- **Party** steps the light through red, orange, amber, green, cyan, blue, violet and pink, one every 1.5 s.
- **Off** parks the head straight up, hides the beam and darkens the lens, and takes the light block away.
- **Hitting it** picks it up and gives the item back. Before that, Occultech asks protection plugins with a
  BlockBreakEvent. A creative player breaking the barrier also removes it, without dropping the item.
- **Saving:** a chunk keeps its strobes in its persistent data (`occultech:strobes`:
  `x,y,z,light,hung,program`). The light and the program survive a chunk reload and a restart.
- **Threads:** each strobe's timer runs on Paper's region scheduler for its block. It runs every tick for the flash
  and party colours, and every second it shows the model to players who came near and checks the barrier. That's
  Folia-safe in itself, but Occultech as a whole isn't yet.

## How it's built

- **Two models for every light:** `occultech_strobe` (floor) and `occultech_strobe_ceiling` (hung, under a turned
  `mount` bone). Both carry every program as a clip, with `idle` = sweep.
  - The light colour is a tint on the `lens` and `beam` bones (`Prop.tint`).
  - Off and the flash hide the beam bone (`Prop.hidePart` / `showPart`).
  - BetterModel keeps the tint and the hidden beam for players who come into view later: checked by walking far
    away and back.
- **Displays:** 6 per strobe (one per bone).
- `python tools/art/decor/strobe_ship.py` writes the two models into `src/main/models` and the 10 icons here.
  - `MythicPackInstaller` installs the models into BetterModel.
  - `tools/art/build_pack.py` packs the icons with BetterModel's build.
- **Code:**
  - `decor/Strobes` (Bukkit-only; the model comes through a `Prop` factory, `BetterModelVisuals::prop`);
  - `decor/StrobeRecords` (pure, unit-tested: `StrobeRecordsTest`, 9 tests);
  - the command in `debug/OccultechCommand`;
  - the self-test's `strobe` check.

## Checked (2026-11-23)

- **Unit tests:** pass, including `StrobeRecordsTest`.
- **Self-test on server b:** 600 passed, 0 failed. The new strobe checks cover:
  - the item;
  - floor and hung placement with the light on the right side;
  - the first program;
  - off putting the light out and a program bringing it back;
  - pick-up leaving nothing behind.
- **In game, survival:**
  - placing on a floor and under a ceiling, with the icons in the hotbar;
  - every program from right-click;
  - the flash and the party colours;
  - off staying off for a player who comes back;
  - everything coming back after a server restart;
  - picking up.

## Notes

- **Server b:**
  - The strobe test rigs (`strobe_t1/t2`, `strobe_paint*`, `strobe_p_*`, `strobe_diag_*`, the review pair) are
    parked in `run-mythic-b/plugins/BetterModel/models-parked`.
  - Their Mythic packs (`StrobeTest`, `StrobePaint`, `StrobeVariants`, `StrobePrograms`) are in
    `MythicMobs/Packs-parked`.
  - b's BetterModel folder holds exactly Occultech's models, and `occultech-pack.zip` was rebuilt from b's build:
    144 item models, including the 10 strobe icons.
  - b runs the new jar.
- **Not done:**
  - the pack isn't published;
  - `run/` doesn't have the new jar;
  - nothing is committed.
  - After publishing the pack, the jar has to be rebuilt and redeployed, or the pack's hash won't match.
