# Fog machine, session 8: shipped in Occultech

The fog machine is an Occultech block (2026-11-23), built like the lava lamp and the strobe. It needs BetterModel;
it doesn't use MythicMobs or Nexo.

**In-game shots** (real 26.2 client on server b, survival, night):

| Shot | What it shows |
|---|---|
| [ingame_placed.png](ingame_placed.png) | a violet fogger just placed, facing the way the player looked, fog rolling from its nozzle; then the cycle's pause with the fog fading; the hotbar icons |
| [ingame_modes_and_party.png](ingame_modes_and_party.png) | right-click to Steady (fog, green LED, hot heater) and Off (heater and LED dark); a party fogger placed facing east, its fog stepping through colours |
| [ingame_restart_and_pickup.png](ingame_restart_and_pickup.png) | the foggers back after a server restart (colour, facing and mode kept); picking up the violet one (the block is gone and the item is back in the hotbar) |

Item icons: [icons_sheet.png](icons_sheet.png).

## How it plays

- **The items:** one per fog colour (white, pink, red, orange, yellow, green, cyan, blue, violet) and party, named
  "Fog Machine (Violet)" and so on.
  - Each is a barrier carrying its colour in its persistent data.
  - Its 16x16 icon is the fogger puffing a cloud of its colour.
  - `/occultech fog give <player> <colour|all> [amount]` (admin only, no recipe); `/occultech fog list` counts the
    machines in loaded chunks.
- **Placing:** ordinary block placement, so protection plugins see a BlockPlaceEvent.
  - The nozzle faces the way the player looks (four directions), so the fog blows away from them.
  - The barrier gives it collision.
- **Right-click** steps through the modes, and the action bar names each one:
  - Bursts (the first): session 7's cycle, warm up 3 s, fog 5 s, pause 7 s;
  - Steady;
  - Off.
  - Sneak + right-click places a block against it as usual.
- **The machine follows the timeline:**
  - the fan clip (`cycle`, `run` or `still`) starts on the same tick as the machine's timer;
  - the heater ring cools to 45% in the pause and heats back in the warm-up (a tint);
  - the status light is amber while it isn't fogging and green while it fogs;
  - off, the heater and light go dark.
- **The fog:**
  - soft fog sprites leave the real nozzle (session 3's outlet, turned to the facing);
  - each sprite makes four long interpolated moves (session 7: 7 updates a sprite), settles at knee height and fades;
  - the fog is tinted the machine's colour; party steps through eight colours, each puff keeping the colour it left
    with.
  - It's decor only: no blindness, nothing to collide with, never saved, and no further than about 4 blocks.
- **Hitting it** picks it up and gives the item back, after asking protection plugins with a BlockBreakEvent. A
  creative player breaking the barrier also removes it.
- **Saving:** a chunk keeps its machines in its persistent data (`occultech:fog_machines`:
  `x,y,z,colour,facing,mode`). They survive a server restart. The sprites are never saved; the machine starts new
  ones.
- **Threads:** each machine's timer runs every tick on Paper's region scheduler for its block. That's Folia-safe in
  itself; Occultech as a whole isn't yet.

## How it's built

- **One model for every colour:** `occultech_fog_machine`.
  - Bones: `body`, `fan`, `glow_heater`, `glow_led`.
  - Clips: `cycle`, `run`, `still`.
  - The prop is turned to the facing by its location's yaw.
  - The fog's colour is the puff items' custom model data colour; the pack's puff models are tintable (session 6).
- **Displays:** 4 per machine, plus its fog puffs while it fogs (up to about 60 on Steady).
- **Generated files:** `python tools/art/decor/fog_ship.py` writes the model into `src/main/models` and the 10 icons
  here.
  - `MythicPackInstaller` installs the model into BetterModel.
  - `tools/art/build_pack.py` packs the icons, the tintable fog puffs and BetterModel's build.
- **Code:**
  - `decor/FogMachines` (Bukkit only);
  - `decor/FogRecords` (pure, unit-tested by `FogRecordsTest`: records, modes, the cycle, the heater curve, facings,
    party);
  - the `fog` command in `debug/OccultechCommand`;
  - the self-test's `fogMachine` checks.
  - `debug/FogSpike` (`/occultech fogtest`) stays as the effect test bench.

## Checked (2026-11-23)

- **Unit tests:** all 77 pass, including the 8 in `FogRecordsTest`.
- **Self-test on server b:** 605 passed, 0 failed.
  - The first run had one failure, the known crash-recovery flake that passes on rerun.
  - The new checks:
    - the item;
    - placing with a facing;
    - the first mode;
    - fog on Steady;
    - off kept;
    - pick-up leaving no block and no fog.
- **In game, survival:**
  - placing with the facing, and the hotbar icons;
  - every mode from right-click, with the heater and light following;
  - violet and party fog;
  - a server restart;
  - picking up.

## Notes

- **Server b:**
  - The fog review models (`fog_machine_paint`, `fog_machine_cycle`) are parked in `BetterModel/models-parked`, and
    the `FogTest` Mythic pack in `MythicMobs/Packs-parked`.
  - b's BetterModel folder holds exactly Occultech's models.
- **The shipping pack** (`src/main/pack/occultech-pack.zip`) was rebuilt from b's clean build: 162 item models,
  including the 10 fog machine icons and the 8 tintable fog puffs. b runs the jar built with it.
- **Not done:**
  - the pack isn't published;
  - `run/` doesn't have the new jar;
  - nothing is committed.
  - After publishing the pack, rebuild and redeploy the jar, or its hash won't match.
