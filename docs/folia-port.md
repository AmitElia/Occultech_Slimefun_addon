# Folia port plan

Goal: Occultech runs on **Folia 26.2** (and so on Canvas and other Folia forks, like the ANO server) with every
feature working: rituals, all 23 bosses, servitors, gear, decor, the Staff Raid, the self-test. One jar, still
working on plain Paper.

Status: Phases 0-8 done (2026-11-28): Occultech runs on Folia and Canvas with SlimeFunCore; blocks, servitors, player gear, the boss engine, every boss, the Staff Raid and the debug tools are region-safe (self-test 607 / 0 on Folia). Left: a 2-client test with real players. Phase 0 findings below.

## Phase 0 findings (2026-11-25)

Test servers: `run-folia/` (Folia 26.2 build 7 BETA + Slimefun Legacy 4.1.61 + MythicMobs 5.13.0 + BetterModel 3.5.0;
`scripts/setup-folia.ps1`, start with `scripts/run-server.ps1 -Folia`, port 25567) and `run-folia-sfc/` (same, with
SlimeFunCore 26.9.48 instead of Slimefun Legacy).

**Platform**
- Folia 26.2 builds are BETA only (latest build 7, 2026-08-25). It boots fine here.
- MythicMobs 5.13.0 and BetterModel 3.5.0 enable on Folia (BetterModel reports `Platform: Folia`).
- Slimefun Legacy 4.1.61 enables on Folia in its "experimental region-owned scheduler mode": machine ticks are
  region-owned, cargo and energy only work on nodes the current region owns. Its addons (Supreme, InfinityExpansion2,
  Networks, FluffyMachines) do not declare `folia-supported`, so Folia refuses them.
- Occultech with `folia-supported: true` dies in `onEnable` at its first `getServer().getScheduler().runTask`
  (`Occultech.java:91`, UnsupportedOperationException). Expected: the survey below is the real crash list, a boot only
  shows the first one.

**SlimeFunCore 26.9.48 (what ANO runs) is not Slimefun.** It's MrTroxy's Folia rewrite, package
`dev.mrtroxy.slimefuncore`, plugin name `SlimeFunCore`. It has no `io.github.thebusybiscuit.slimefun4` classes and
no compatibility layer. ANO's addons (Supreme, InfinityExpansion2, Networks, FluffyMachines, ExoticGarden,
ExtraTools, ...) are **compiled into the jar as built-in modules** (`ModuleCatalog.builtIn()`), not loaded as plugins.
On `run-folia-sfc` Occultech is refused at load (`Unknown/missing dependency plugins: [Slimefun]`), and even with that
fixed none of its Slimefun imports exist. SlimeFunCore itself boots fine (1812 items, 41 recipe types, SQLite storage).

What an **external** addon gets (`SlimefunCoreAddon` + `AddonRegistrationContext`):
- data-style registration: `registerItem` (`AddonItemRegistration` builder: id, name, material, group, research, lore,
  custom model data, placeable, behaviors, flags), `registerRecipe` (`RecipeDefinition`: type key, output id,
  ingredient ids), `registerResearch`, `registerItemGroup`, `registerItemFamily`;
- `registerBehavior(key, ItemHandler)`: use, block break, block place, bow shoot, entity hit/interact/kill, consume,
  drop, projectile hit, `WearableTickHandler` (worn-armor ticks);
- `SlimeFunCoreAPI.getInstance().registry()`: public `CoreRegistry` (look up items by id, `registerRecipeType`),
  plus events (`SlimefunBlockPlaceEvent`/`BreakEvent` carry the item definition);
- `SchedulerService` (Folia-aware region/entity/async helpers).

What it does **not** give external addons: block tickers, block menus (inventories), and per-block data storage.
Those (`registerTicker`, `registerMenu`, `registerPersistentMenu`, `BlockTickContext`/`StoredBlock`) exist only for
built-in modules. So Occultech's blocks (altar, bowls, shrines, nexus, machines, idols, mirror, ...) must run their own
ticks, menus and saved state - the way our decor blocks already do (chunk PDC + region timers).

**This changes the port.** It isn't just a threading port: the Slimefun layer (51 files: `setup/` 4, `items/` 40,
`debug/` 6, `Occultech.java`; most used: SlimefunItem 35, SlimefunItemStack/RecipeType/ItemGroup 25 each,
BlockStorage 23, BlockMenu 15, BlockTicker 12) has to be rebuilt on SlimeFunCore's API, or behind a seam that serves both.

## Why Folia, not Canvas

Canvas is a Folia fork with the same threading rules. Building and testing against upstream Folia keeps us on the
PaperMC API and its docs; code that is correct on Folia runs on Canvas. We do one extra smoke test on Canvas at the end.

## What Folia changes (the rules we port to)

- **No main thread.** `Bukkit.getScheduler()` (BukkitScheduler/BukkitRunnable) throws. Use:
  - `getRegionScheduler()` for work at a location (blocks, a fight's arena),
  - `entity.getScheduler()` for work that follows an entity (a player, a boss); it retires itself when the entity is removed,
  - `getGlobalRegionScheduler()` for world-free bookkeeping (no block/entity access),
  - `getAsyncScheduler()` for file IO.
- **Regions own their chunks.** Code may only touch blocks/entities in the region it runs on. Check with
  `Bukkit.isOwnedByCurrentRegion(loc|entity)`. Cross-region work = schedule onto the other region and hand the result back.
- **`Entity.teleport()` is unsupported**: use `teleportAsync()` (returns a future).
- **Events fire on the region thread that owns the subject**, so two events can run at the same time on different threads.
- **Shared state is shared between threads.** Maps/sets read by tasks in several regions need concurrent collections or
  per-region ownership.
- `plugin.yml` needs `folia-supported: true`, or Folia refuses the plugin.

## Survey (2026-11-25)

180 source files, ~44.5k lines.

| Hazard | Count | Where |
|---|---|---|
| `Bukkit.getScheduler()` calls | ~70 in 32 files | heaviest: ArcaneAltar (9), SelfTest (7), BossService (4), TalismanService, RitualSigil, OccultCodex, GearListener, AbyssalAnchor |
| Global repeating loops | ~15 | BossService tick + move, RaidService, GearListener, HeldWeapons, HollowGearListener, TalismanService (scan, draw), CustomBlockService.faceHeld, DecorationService.render, BlockSkinService.validate, GallusEgg.steer, BetterModelVisuals, ShowcaseLoop, StudioCamera |
| `.teleport(` | 70 in 42 files | boss behaviors (arena leash, blinks, Volley, Tempest...), every raid Signature, ServitorService, MinionService, TalismanService |
| Global entity/player sweeps (`getOnlinePlayers`, `getEntities`) | ~40 | StaffRaid, TalismanService, BlockSkinService, ClearLagGuard, the gear listeners |
| Plain mutable collections in services | ~194 fields | 11 already `ConcurrentHashMap` |
| Slimefun `BlockTicker`s | 12 items | RitualAltar, OfferingBowl, ArcaneAltar, ServitorShrine/Nexus, ProducerBlock, FrenzyIdol, ScryingMirror, GuardianEye, WindChime, DecorationBlock, TrophyBoard |

## Decisions

- **Target: SlimeFunCore only** (user, 2026-11-25), to run on ANO. Slimefun Legacy support is dropped for now; the
  Slimefun calls still live only in `platform/`, so a Legacy backend could come back later without touching the rest.
- **Registration timing** (from the jar): `registerAddon` throws unless SlimeFunCore is enabled and registration is
  still open. SlimeFunCore finalizes on the global scheduler one tick after enabling and waits for plugins that depend on
  it, so Occultech uses `depend: [SlimeFunCore]` and registers in `onEnable`.

- **Heartwood Aegis recipe** (user, 2026-11-25): Hollow Heart dropped from its Assembler recipe, so every machine
  recipe fits SlimeFunCore's 6 input slots.

## Open questions

1. Our Mythic bridge (MythicBody skills, `occultechHit` mechanic, BetterModelVisuals timer) on the right threads.
2. Optional plugins on the target (ClearLaggEnhanced, Nexo, WorldGuard) and their Folia builds.
3. Whether ANO's SlimeFunCore build ever adds a public ticker/menu API (asking MrTroxy could save Phase 3 work).
4. How SlimeFunCore's guide shows our groups (slots 36-39), recipe types and looks: needs a client (not checked yet).

## Slimefun layer

Today `setup/`, `items/`, `debug/` and `Occultech.java` import the slimefun4 API (51 files). The port replaces it
with SlimeFunCore through a small Occultech-owned seam in a new `platform/` package; the rest of the code talks to
Occultech types:
- **registration** (`platform/sfcore`, the only package importing `dev.mrtroxy.slimefuncore`): `OccultechAddon
  implements SlimefunCoreAddon`; groups, items (from recipes.yml via `AddonItemRegistration`), recipes, our recipe
  types (ritual circle, arcane altar, occult machine) via `CoreRegistry.registerRecipeType`, researches; held-item and
  worn-armor behaviors as `ItemHandler`s. Item ids stay `OCCULTECH_*`; research ids keep their numbers.
- **item identity**: "is this stack OCCULTECH_X" (today `SlimefunItem.getById`/`getByItem`) through the registry.
- **Occultech-owned block runtime**: block id + state in chunk PDC (like LavaLamps/Strobes/FogMachines), menus as our
  own inventories saved in that state, ticks from region timers per loaded block, place/break through Bukkit events
  (and SlimeFunCore's place/break events for its own protection checks). This replaces `BlockStorage`,
  `BlockMenu(Preset)`, `BlockTicker`, and our blocks no longer depend on any Slimefun storage.
- plugin.yml: `depend: [SlimeFunCore]`, `folia-supported: true`. Compile against the SlimeFunCore jar installed into
  `./libs` (provided scope), like Slimefun Legacy today.
- No world migration: ANO has no Occultech blocks yet. Old Legacy-era test worlds are reset.

## Design decisions

- **One scheduler facade.** New `core/Tasks` (Bukkit-only, no Slimefun) with `at(location, ...)`, `on(entity, ...)`,
  `global(...)`, `async(...)`, each returning a cancellable handle. It detects Folia at startup
  (`io.papermc.paper.threadedregions.RegionizedServer` class present) and on Paper maps every call to the region APIs
  too (Paper implements them on the main thread), so there is only one code path. A build check (unit test scanning
  sources, or a Maven enforcer rule) bans `getScheduler()` and `BukkitRunnable` outside `core/Tasks`.
- **A fight lives on its arena's region.** Each `BossFight` gets its own region task (tick every 5, move every 1) at the
  altar, instead of one global loop over all fights. Arena and players stay within a few dozen blocks, so they share a
  region; players or adds that leave the arena's region are handled per entity (`entity.getScheduler()`), never touched
  from the fight's thread. `BossService.fights` becomes a `ConcurrentHashMap`; the overlap check reads a snapshot.
- **Per-player loops become per-player entity tasks.** GearListener, HeldWeapons, HollowGearListener, TalismanService,
  CustomBlockService.faceHeld: one entity-scheduler task per player started on join (and for players online at
  enable), retired automatically on quit. No `getOnlinePlayers()` sweeps that touch entities.
- **Teleports go async.** One helper `Tasks.teleport(entity, loc)` (`teleportAsync` everywhere; same-tick on Paper).
  Boss logic that relied on "teleported this tick" (blinks, arena leash, kidnap seat) is reviewed by hand.
- **Cross-region features** (they move things between far-apart places):
  - **Servitor Nexus** routing between linked shrines: hand items between regions with a two-step schedule
    (take on the source region, deposit on the target region, give back on failure) - same "never lose, never dupe"
    rule as the crash ledgers.
  - **Pending rewards / combat logs / showcase.yml / raid-arena.yml**: file writes move to the async scheduler with a
    single writer per file.
  - **Staff Raid**: the arena is one place; 25+ players there should stay one region, but the raid's own tick and
    event bar get the same per-arena region task as fights.
- **State ownership.** Each service's maps are reviewed: data keyed by location and only used by that location's
  region stays plain only if every access is region-local; everything else becomes concurrent or is copied before use.

## Phases

Order: threading first while Paper + Slimefun Legacy still runs the self-test (Phase 1), then the Slimefun swap
(Phase 2), after which the dev server is `run-folia` (Folia + SlimeFunCore) and every later phase is tested there.
Each phase ends with a green `./mvnw.cmd test` and a green self-test on its server.

**Phase 0 - Folia test server and facts** - DONE 2026-11-25 (findings at the top).

**Phase 1 - Threading foundation** - DONE 2026-11-25 (tested on Paper + Legacy)
- `core/Tasks`: `at` (location's region), `on` (entity), `global`, `async`, timers with a cancellable `Handle`,
  `Tasks.Task` (BukkitRunnable-style base), `Tasks.teleport` (teleportAsync on Folia, plain teleport on Paper).
  `FoliaSafetyTest` fails the build on any `Bukkit.getScheduler()`, `BukkitRunnable/Task/Scheduler` or
  `.teleport(` outside `Tasks`.
- Every scheduler call and all 70 teleports converted. One-shot tasks got their real owner (the block, the display,
  the player, the decoy); effect timers (AirEffects, FloorDecals, RitualSigil fold) run on the display they animate.
- **Still on the global scheduler** (correct on Paper, wrong on Folia because they touch entities/blocks; each is
  moved by its phase): RaidService tick (7), GearListener, HeldWeapons,
  ShowcaseLoop (8). (Phase 4 moved GearListener, HeldWeapons, HollowGearListener, TalismanService and
  CustomBlockService.faceHeld to per-player tasks.)
  (Phase 3 moved MinionService, GallusEgg, ServitorService, DecorationService, BlockSkinService and Holograms.)
  Also global for now: SelfTest/Showcase delayed steps and MythicReloadWatch (8, 5).
- Teleports are async on Folia: code that reads an entity's position right after moving it is reviewed in 5-7.
- Verified 2026-11-25 on Paper + Legacy: 78 unit tests green; self-test 600-601 passed. Failures that the last
  pre-port commit shares on the same world: ghost shrine x3 (its spot holds WHITE_CONCRETE: a dirty test world) and
  "Guardian Eye beams a hostile mob". "Drowned Elder glides back toward the altar" is flaky (2 of 4 runs failed,
  across both builds; the Elder needs to move freely for ~2 s of its 3 s window). Reset the test world before
  relying on those four.

**Phase 2 - Swap to SlimeFunCore** - DONE 2026-11-25 (on `run-folia`: Folia 26.2 + SlimeFunCore 26.9.48)
- `platform/` (no Slimefun imports) mirrors the old Slimefun calls so item classes kept their shape: `OcItem`
  (SlimefunItem), `OcItemStack` (SlimefunItemStack), `OcBlocks` (BlockStorage), `OcMenu`/`OcMenuPreset` (BlockMenu,
  BlockMenuPreset), `ChestGui` (ChestMenu), `handlers/` (BlockTicker, BlockBreak/Place/UseHandler, ItemUseHandler,
  RightClick), `ItemIds` (`slimefun:slimefun_item`), `BlockGuards`, `Platform.slimefun()` (a `SlimefunBridge`).
- Block runtime (`BlockRuntime`): block id, data and menu contents in the chunk's PDC (`occultech:blocks`), ticks
  every 12 ticks per chunk on its region, menus open on right-click, explosion/piston proof. Placement stays
  SlimeFunCore's (it refuses non-placeable items, keeps protection and drops the block's item; our records are written
  at MONITOR). Our break handlers run at HIGH, before SlimeFunCore's HIGHEST.
- `platform/sfcore/SfcBridge` (the only SlimeFunCore imports): item family `occultech`, 4 groups (guide slots
  36-39), 127 items, 127 guide recipes, 6 Occultech recipe types (display-only, registered outside the addon
  transaction), 23 researches (`occultech_<key>`, legacy ids 262000+). Protection, research checks and other addons'
  items go through it too; the Arcane Altar imports SlimeFunCore's Ancient Altar recipes.
- **Item looks**: SlimeFunCore builds some of our stacks itself (its crafting multiblocks, its machines, the guide)
  from the plain definition (no item model, worn-armor asset, attributes, durability, block state). `platform/ItemLooks`
  brings any such stack up to its full look the moment a player touches it (pickup, click, container open/close,
  join; Bukkit events only); stacks Occultech builds carry an `occultech:look` mark. Guide icons also get our looks
  through SlimeFunCore's item-template map (reflection; only modules have an API for it). If that breaks, only guide
  icons go plain. Asking MrTroxy to expose `registerItemTemplate` to addons would remove the reflection.
- **A bad registration disables all of SlimeFunCore** (its finalize validation is all-or-nothing): keep every item's
  group/family/research valid; any new registration must be tested on `run-folia` before it ships.
- **The machines are SlimeFunCore electric machines** (Forge, Condenser, Assembler): item behaviors
  `menu.electric_smeltery` + `machine.electric`, `registry().registerMachine(id, ElectricMachineSpec(capacity,
  energy/tick, speed, group, 6, 2))` (which also registers the energy component) and
  `registry().registerMachineRecipeGroup(group, recipes)`, both through the public core registry, before the addon
  transaction. So: real energy network, cargo, SlimeFunCore's menus and recipe processing, machine stats in the guide.
  (Phase 2's first pass wrongly concluded addons can't use power; only the addon-context API lacks it.) The menu has 6
  inputs; the Heartwood Aegis recipe was cut to 6 (Hollow Heart dropped) to fit.
- `/occultech` runs on the region of the player (console: spawn); self-test steps run at spawn's region.
- `PlatformBoundaryTest`: no slimefun4/CS-CoreLib anywhere, SlimeFunCore only in `platform/sfcore`.
- Verified: 79 unit tests; boot clean (no exceptions); self-test on Folia 473 passed, 133 failed. Passing: every
  registration check, the crafting ritual end to end, the summoning ritual spawning its boss, Arcane Altar infusion,
  machine layouts/recipes, servitor contracts, circle detection. Failing: boss fights (still on the global thread:
  leftovers, saved state, rewards, Mythic `/mm reload` dispatch) and what follows from them (circles stay bound, so
  the upgrade rituals after a fight don't start). Not checked yet: the guide in a client.
- Known gaps: shift-click puts items only into free menu slots (none with a handler, e.g. not an Offering Bowl);
  SlimeFunCore cargo doesn't reach our menus (fixed 2026-12-06: storage endpoints, docs/folia-readiness.md); blocks set up by the self-test aren't known to SlimeFunCore (breaking
  them by hand drops vanilla items).

**Phase 3 - Occultech blocks on Folia** - DONE 2026-11-25
- Pattern: a global timer may only *schedule*; each block/entity is touched by a task on its own region
  (`Tasks.at` / `Tasks.on`), and anything shared between regions is a concurrent collection.
- Holograms, DecorationService (one global animation clock; each decoration renders on its region with that frame,
  so orbit steps stay in step), BlockSkinService (validator checks each skin on its region), ServitorService sweep:
  per-region checks; their non-saved displays are dropped on chunk unload.
- Servitor Nexus: a shrine uses its Nexus's store only when `Tasks.owns(nexus)` (new in `core/Tasks`; the 24-block
  link range keeps both in one region while loaded); otherwise it works from its own store that tick. No item ever
  crosses regions, so nothing can be lost or duplicated.
- MinionService: an entity task per minion (expiry, following, orders); the owner and a commanded target are only
  read where owned, catching up to a far owner goes through the owner's thread then the minion's.
- GallusEgg: an entity task per mount (rider and mount share a region).
- Runtime maps keyed by block or player in RitualService, ArcaneAltar, ServitorService, MinionService, GallusEgg,
  ProducerBlock, GuardianEye, WindChime, CosmeticListener are concurrent. Shutdown cleanup tolerates other regions.
- Verified on run-folia: 79 unit tests; self-test 475 passed / 131 failed (Phase 2 run: 473 / 133). Fixed: Trophy
  Board model, Prismatic Netherrack flames. No exception from a Phase 3 class; all remaining ones are BossFight
  (Phase 5), RaidArena/StaffRaid (Phase 7) and self-test steps after a stuck fight.
- Left for later: the Scrying Mirror reads its linked circle's fight (Phase 5); CustomBlockService.faceHeld is per
  player (Phase 4).

**Phase 4 - Player gear** - DONE 2026-11-27
- `core/PlayerLoops.every(plugin, name, period, (player, ticks) -> ...)`: one entity task per player per loop, started
  for everyone online and on join, ending when they leave. Each task counts its own ticks, so per-player timing
  ("every 20 ticks", Wyrmbreath's fire cadence, footprint ages) never skips or doubles a step.
- Moved onto it: GearListener (frenzy, double jump, Abyssal armor), HeldWeapons (Wyrmbreath, Gaze, Censer),
  HollowGearListener (set effects, Aegis), TalismanService (scan; draw = size easing, halo, trail, footprints) and
  CustomBlockService's held-block facing. Their shared counters became the per-player count, passed to the helpers.
- Per-player maps in those classes and the item cooldowns (Anchor, Choir Bell, Bone Scepter) are concurrent.
- Abyssal Anchor: it stops if it would fly out of the thrower's region (removed on its own thread). A footprint left
  in another region is removed there. Resource pack sends and the Talisman shutdown reset go per player.
- Verified on run-folia: 79 unit tests; self-test 475 / 131, the same as Phase 3 (no new failures, no loop errors).
  **Not exercised**: the self-test runs with nobody online, so the per-player loops themselves need a player on the
  server (a one-client smoke test: equip gear, hold Wyrmbreath, carry talismans).

**Phase 5 - Boss engine** - DONE 2026-11-27
- Each fight runs on the region that owns its arena centre: `BossService.run(fight)` starts its own tick (every
  STEP) and move (every tick) region timers; `onFightEnded` cancels them. No global fight loop remains.
- Fight registry and the other shared maps (reservations, banish requests, hints) are concurrent.
- Arena chunks are held with coordinate tickets through `core/ChunkHolds`, a counted registry: Paper keeps one
  plugin ticket per plugin per chunk, so an ending fight used to release the self-test's (and any other Occultech)
  hold on the same chunk. Nothing loads chunks synchronously any more.
- Rewards go to an online fighter on their own thread; `pending-rewards.yml` is under one lock. Combat logs are
  written off-thread (`Tasks.async`, which runs inline without a server for unit tests).
- **Mythic on Folia applies a mob file a tick or so after the spawn**: it reset the carrier's max health (and the
  health with it) and set it despawnable, after Occultech's setup. `BossFight.guardCarriers` (every tick) puts back
  the scaled max health with the health Occultech last saw or set (`setBossHealth`) and the never-despawn rules.
  `MythicBody.stop` now despawns, removes and unregisters the active mob (Mythic's own clean-up comes late on
  Folia). `MythicReloadWatch` re-checks each fight on its own region.
- Fixed on the way: the test item helper and `MenuUtils.keyOf` treated other addons' Slimefun items as vanilla
  (the old `SlimefunItem.getByItem` knew every addon; `OcItem.getByItem` only ours): any-Slimefun-item lookups use
  `ItemIds.of` now (ritual/altar/servitor matching, the Codex's ingredients, the servitors' vanilla check).
- Self-test on Folia: holds one connected area around spawn, the altar and the upgrade circle (so it's one region with
  nobody online), dispatches `/mm reload` on the global thread, checks Mythic's carrier clean-up after 5 s.
- Verified on run-folia: 79 unit tests; self-test **602 passed / 5 failed** (Phase 4: 475 / 131). Left: two "glides
  back toward the altar" checks (velocity-driven bosses barely move with nobody online on Folia; failing since
  Phase 2 - Phase 6), Doppelganger's scoreboard team (Folia has no scoreboard API - Phase 6), the raid arena's floor
  lookups and slot refill (Phase 7), and "Hollow Warlord drops no vanilla loot" (rotten flesh; comes and goes, most
  likely a wild zombie on the superflat test world).

**Phase 6 - Boss behaviors** - DONE 2026-11-27
- The "glides back" failures (since Phase 2 on Folia) were a carrier-guard gap: when Mythic's late mob-file reset came
  before the guard's first look, the guard took the reset health (20 of ~1000) as real, so the Warden burst its hand
  out (below a third) and the Drowned Elder surged, both holding still. `scaleHealth` now seeds the guard's health at
  spawn; both glide back again.
- Doppelganger: the dark copy's violet outline used a scoreboard team; Folia has no scoreboard API, so there it keeps
  the default white outline (cosmetic only).
- `BossFight.playersInRadius` asks for nearby players around the arena instead of reading every player in the world.
- A main boss that strays into another region (past the arena) is never touched by the fight: it's teleported back
  from its own thread (one trip) and the fight waits; `end()` removes bosses and extras that drifted into another
  region on their own threads. The leash's particles show where the boss lands (teleports finish later on Folia).
- Audit: no other scoreboard, world-wide entity scan or teleport-then-read in the behaviors.
- Verified on run-folia: 79 unit tests; self-test **606 passed / 1 failed** (the raid's slot refill, Phase 7). The log's
  other errors: the raid arena's floor lookups (Phase 7) and MythicMobs' own metrics timer using the Bukkit
  scheduler on Folia (Mythic's bug, harmless).

**Phase 7 - Staff Raid** - DONE 2026-11-28
- The raid ticks on its arena's region (`RaidService.tickRaid`, one region task per raid); only the performance-budget
  check stays global. Its slot fights and the Council were already fights on the arena's centre (Phase 5), and the
  signatures, hazards and Council conductor all run inside those fight ticks, so nothing else moved.
- `RaidArena.hold` keeps the arena (plus a chunk around it) loaded for the raid's whole run, so the arena is one
  region: refills between fights and players anywhere on the floor stay on the raid's thread.
- Raid commands that read or change the arena (`start`, `stop`, `skip`, `hp`, `status`, `stage`, `demo`, showing the
  arena) re-run on the arena's region; `begin`/`startDemo` refuse to run off it. `event spawn` inside an arena on
  another region spawns a local 20-block fight instead.
- The respawn point at the arena's edge is read once at the start (respawns run on the player's thread). Server-wide
  sounds play on each player's own thread; players in the arena are found with a nearby-player check; the event bar
  treats players on other regions as outside the arena.
- Chlo's kidnap seat: Folia's same-region teleport is instant for a lone entity, but an entity with a passenger is
  re-sent to every client on each teleport (checked in the 26.2 Folia jar: `Entity.teleportAsync` clears and re-adds
  the tracker when there are passengers). The seat was teleported every tick with a player on it, so on Folia it now
  has gravity and is flown by velocity instead. Needs a look with a real client (Phase 8's 2-client test).
- Self-test: the raid steps run on the arena's region (its chunks held while they run); the end of the run goes back
  to spawn's region.
- Verified on run-folia: 79 unit tests; self-test **607 passed / 0 failed**. The log's only errors are MythicMobs'
  metrics timer (its bug) and OSHI's Windows performance-counter warning at boot.
- Headless runs: the console needs a moment after "Done (" before `occultech` is registered, and Windows PowerShell
  writes a byte-order mark before the first line it pipes in (send a blank line first).

**Phase 8 - Tooling + verification** - DONE 2026-11-28 (except the 2-client test)
- `/occultech` commands re-run on the region they act on: coordinates they name (`begin`, `restock`, `inspect`,
  `setslot`, `fogtest ... at`), a named player (`lamp|strobe|fog give`, `unlockhalos`, `fogtest ... <player>`) on that
  player's thread, `fights end N` on that fight's arena, `showcase` and `selftest` at spawn, everything else where the
  sender stands (console: spawn). Raid commands go to the arena (Phase 7).
- `inspect shrines` reads each chunk on its own region, loading it first (Occultech's block data lives in the chunk;
  on Paper `getBlockAt` used to load it as a side effect). `models` looks 96 blocks around on Folia instead of every
  world's entities.
- Showcase: game rules are server settings, changed on the global region (the first Folia build threw there);
  wild-mob clearing and `clear` read only the showcase's own chunks. ShowcaseLoop resets each demo on its own region.
  StudioCamera finds the turntable mannequin on the studio's region once the player has arrived.
- Self-test: the vanilla-loot check reports each item's age and position. That found the old on-and-off "Hollow
  Warlord drops no vanilla loot" failure: the Guardian Eye test's own target husk dies to the beam ~20 s earlier at
  that circle and drops rotten flesh; the Eye test now removes what its husk dropped.
- Verified: Folia self-test **607 / 0** after the husk fix; Canvas 26.2 (build 941) self-test 606 / 1 before it (the
  husk's rotten flesh, the only failure). Showcase build, `inspect shrines`,
  `fights`, `models` and `showcase clear` run cleanly on both; no region-thread errors in either log.
- `run-canvas/` (port 25569): Canvas from `run-nexo/canvas.jar` with run-folia's plugins, for smoke tests.
- Not done: the 2-client test (a real fight and the raid with two players: telegraph/hit timing, Chlo's flying
  kidnap seat, per-player gear loops, guide icons and item looks, powered machines with a generator). It needs the
  user's clients.

Rough size: 11-14 sessions. Phases 4, 6 and 7 split by package and can run in parallel once Phase 3's block runtime
is in; Phase 5 must land before 6 and 7.

## Risks

- **SlimeFunCore's addon API is young** and only covers registration and item behaviors. If something we need is
  missing (custom recipe type display in the guide, guide entries for our multiblock circles), we work around it or ask
  MrTroxy. The Occultech-owned block runtime keeps us independent of its storage either way.
- Between Phase 2 and Phase 8 the plugin only runs on Folia + SlimeFunCore; Paper + Legacy servers (the old test
  servers, `run-mythic-b`) stop being valid test beds for Occultech.
- SlimeFunCore 26.9.48 is a single jar we got from the ANO panel; if ANO updates it, recheck the addon API.
- Boss attacks that hit players far from the arena (beams, projectiles leaving the region) need care; arenas are small
  so this should be rare.
- Timing: async teleports and per-region ticks change tick ordering; telegraph/hit timing gets checked in the 2-client test.
- The self-test relies on `entity-activation-range: 0` and unattended fights; Folia only ticks regions with loaded
  chunks, so the self-test may need chunk tickets around its arenas.
