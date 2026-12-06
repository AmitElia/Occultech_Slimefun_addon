# Folia readiness (large server pass, 2026-12-06)

Target: the ANO server (Canvas, a Folia fork, + SlimeFunCore 26.9.48 + Nexo), busy, with many boss fights running at
the same time in different parts of the world. This pass follows the port (docs/folia-port.md). Boss balance, effects
and animation were out of scope.

## 1. Messages stay local

Checked: every `broadcast`, `getOnlinePlayers()` loop, world player list, title, action bar, boss bar and loud sound.

- Fight messages (`BossFight.broadcast`), the fight's boss bar, its titles and sounds already reach only players
  near the arena (`getNearbyPlayers` around the arena centre, arena radius + 16). Sounds are played at a location with
  volume 3 or less (heard within 48 blocks).
- Ritual, servitor, item and gear messages go to the player involved only.
- The Staff Raid's chat lines, event bar and sounds go to everyone online. That is its design (docs/staff-raid.md:
  "server-wide event boss", run by admins), so it stays.
- **Fixed:** BetterModel props looked at every player in the world to decide who sees them (reading players on other
  regions). They now ask for players within 48 blocks of the prop.
- Left as is: boss and Hollow-gear lightning (`strikeLightningEffect`, visual only). The game plays its thunder to
  every client within view distance of the bolt. Paper's `lightning-strike-distance-limit` in the world config caps
  that if it's a problem.

## 2. Concurrency and edge cases

Fixed:
- **Two summons at once.** The "another fight too close" check (`bosses.min-fight-distance`, arenas apart) and the
  reservation were two steps. Two altars on different regions could both pass the check before either reserved.
  `BossService.tryReserve` now checks and reserves under one lock.
- **Death or quit during a fight.** The event fires on the player's thread, and it updated every fight's state
  (the excused set, the presence map, the combat log) from that thread. Fights on other regions were changed from the
  wrong thread. Now the "in the arena" check runs on the player's thread, and the change is handed to each fight's own
  region (`BossFight.onFightThread`). The excused set is concurrent as well.
- **Reward queue.** `pending-rewards.yml` was written in place: a crash mid-write could leave a broken file and lose
  kept rewards. It is now written to a temp file and moved over the old one (still under the lock, still before the
  reward is let go).
- **Combat logs.** Two fights of the same boss ending in the same second wrote the same file name, and one log was
  lost. Names now end in a short random tail.
- Two shared maps (Staff Raid saved skins, the studio camera's sessions) made concurrent.

Checked, already right (from the port):
- Each fight ticks on its arena's region, and its arena chunks are held loaded (`ChunkHolds`). Held chunks that touch
  form one region, so an arena never spans a region border while it runs.
- `BossFight.CURRENT` is a ThreadLocal, set and cleared around each hit: one region thread runs one fight's hit at a
  time.
- Players who teleport, change world, die or leave are found again each tick by distance to the arena. The boss bar
  drops anyone who isn't near any more. Bosses that stray into another region are moved back from their own thread.
- A restart mid-fight brings the fight back from its saved state. A crash mid-ritual or mid-infusion gives the
  offerings back once (the ledgers). The self-test covers all three.
- Combat logs are written off the region threads. Rewards for online players go out on that player's thread.
- `FoliaSafetyTest`: no Bukkit scheduler or `Entity.teleport` outside `core/Tasks`.

## 3. Servitors

The shrine, its spirit, the Ward and the Nexus links run on the shrine's region. What was wrong:
- **Work areas over a region border or into unloaded chunks.** A shrine reads blocks and entities up to 12 blocks out
  (Acolyte with a tether) and its Ward spirit patrols up to 22 blocks out. On Folia, touching a chunk another region
  owns throws. On Paper, reading a block in an unloaded chunk loads it. A shrine near a border failed every tick and
  logged a warning each time. Now the work area only includes loaded chunks of the shrine's own region (`core/Regions`).
  Item and sheep scans are clipped to those chunks. The Acolyte only serves an altar whose whole circle is on the
  shrine's region. The spirit never moves into another region's chunk. A spirit left on another region after a region
  split is removed on its own thread and replaced.
- **Nexus link.** A shrine uses its Nexus's store only if the Nexus's chunk is loaded and on the same region.
  Otherwise it works from its own store that tick. No item ever crosses regions, so nothing can be lost or duplicated.
- **Nexus "Empower all" and overview** wrote to, and read, other shrines' chunk data from the clicking player's thread.
  Each empower now runs on that shrine's own region. The overview only reads shrines on the player's region.
- **The sweep** treated a shrine in an unloaded chunk as broken. It now waits for the time-out instead.
- Shrine fields that other threads read (the Ward check on a mob spawn, the cap, the overview) are volatile. The
  shrine menu's range readout cache is concurrent and cleared when the shrine breaks.

Saving: contracts, store, tether, owner and empower time live in the shrine's chunk data (`OcBlocks`, saved on every
change and on unload). Timers are wall-clock: a shrine never makes up for time its chunk was unloaded.

## 4. Machines and automation

- **Occult Forge, Soul Condenser, Hollow Assembler** are SlimeFunCore's own electric machines (since the port):
  `registerMachine` with an `ElectricMachineSpec`, which also registers their energy component, and their recipe
  group. SlimeFunCore's energy network powers them. Its cargo nodes and the Networks addon (importers, exporters,
  grids) reach them through SlimeFunCore's machine storage endpoint. Checked in its jar: cargo and Networks find a
  machine by SlimeFunCore's stored block and the machine spec, never by the block's material. So the custom-block look
  (a note block) and the display skins don't get in the way. Right-click opens SlimeFunCore's machine menu: Occultech
  has no handler for them, and its note-block guard runs after SlimeFunCore's menu listener.
- **Fixed: placed Occultech blocks were never SlimeFunCore blocks.** SlimeFunCore stores a placed block (and so runs
  it as a machine, powers it, and lets cargo and Networks reach it) only if the placed stack carries
  `slimefun:slimefun_block` (checked in its jar: `SlimefunBlockLifecycleService.place` reads only that key; without it
  the placement is "ignored" and stays a vanilla block). Occultech's stacks carried only `slimefun:slimefun_item`, and
  `ItemLooks` replaced the stack's data of the ones SlimeFunCore built, dropping the key. So a Forge, Condenser or
  Assembler a player placed was an Occultech block on its own: no energy, no recipes run, no cargo. Breaking any
  placed Occultech block also gave the vanilla block back, not the item (Occultech's break handlers leave the item
  drop to SlimeFunCore, which didn't know the block). Now every
  Occultech block stack carries the key (`OcItemStack`), old stacks get it the next time a player touches them
  (`ItemLooks`), and blocks already in the world are handed to SlimeFunCore when their chunk loads
  (`BlockRuntime.adopt`, 5 s after the load so SlimeFunCore has read its own records first; it skips any block it
  already has). The self-test only placed machines from code, so it never saw this.
- **Fixed, skins mode (any server with Nexo, like ANO):** there the Forge is a real blast furnace and the Assembler a
  real crafter. Vanilla hoppers would fill their hidden vanilla inventory, and the blast furnace would smelt on its own.
  Hoppers and droppers now never move items into or out of an Occultech block. Cargo and Networks still can.
- **New: Occultech's menu blocks are reachable by cargo and Networks.** SlimeFunCore gives addons no storage API, so
  until now nothing could reach the Servitor Shrine and Nexus stores, the Arcane Altar or the producers (Brood Egg,
  Phantom Roost, Pearl Bed, Ember Brazier), though their menus said otherwise. `platform/sfcore/SfcStorage` adds a
  storage endpoint for each at startup (by reflection into SlimeFunCore's registry). The endpoint is SlimeFunCore's own
  `InventoryStorageEndpoint` over the menu, limited to the slots the block opens to automation (the shrine's store,
  never its contract or tether slot). SlimeFunCore only serves a block it stores itself, which the fix above takes
care of. A change is only written if the menu still holds what SlimeFunCore read. If
  SlimeFunCore changes its internals, startup logs it, and only these menus lose automation. The machines don't
  depend on it.

## Self-test additions

After the Nexus steps (`SelfTest.automationLinks`):
- an Occultech block's item carries Slimefun's block id, and an item that isn't a block doesn't;
- Slimefun stores the Nexus and a shrine handed to it (what a chunk load does for old blocks);
- an Occult Forge placed through SlimeFunCore is stored by it, has an energy component, cargo and Networks reach it,
  and 8 items go in through the storage path cargo and Networks use;
- items go into and come out of the Nexus store through that path, never more than it holds;
- cargo uses a shrine's store and never its contract slot;
- a work area skips unloaded chunks (and never loads them); the shrine's own area is on its region.

Results (2026-12-06, `run-folia`, fresh world): unit tests 79 passed; self-test **644 passed, 0 failed**. On the old,
dirty test world the same build also showed the four known dirty-world/flaky failures (ghost shrine x3, Guardian Eye),
which a reset clears (docs/folia-port.md).

## Needs the real server (multi-client)

- **Real cargo and Networks transfers:** place a Forge and a Nexus by hand, connect cargo nodes and a Networks
  importer, exporter and grid, power the Forge with a generator, and check items flow both ways and the Forge crafts.
  The self-test drives the same storage path, but not the cargo node or Networks tick.
- **Placing and breaking by hand,** now that Slimefun stores Occultech blocks: place a Forge, Shrine, Nexus, Altar and
  a circle glyph; each should drop its own item when broken (once, not twice), keep its Occultech menu, and the Forge
  should open Slimefun's machine menu. On a world with blocks placed before this fix, check they get adopted
  (`/sf` debug or a cargo node reaching them) after their chunk loads.
- **Two fights at once on two regions,** far apart, each with players, plus a third summon attempted between them
  (should be refused). Check that chat, bars and sounds stay with each group.
- **A shrine at a region border:** two players far apart load two regions, with a shrine whose area spans the border
  where they meet. The shrine should keep working on its side, without warnings in the log.
- **A Nexus whose shrines sit across a region border:** shrines on the far side fall back to their own store.
- Player death, quit and rejoin during a fight; rewards waiting for an offline fighter.
- Skins mode with Nexo: a hopper pointed at a Forge does nothing; cargo still works.
- Still open from the port: telegraph and hit timing, Chlo's flying kidnap seat, per-player gear loops, guide icons.
