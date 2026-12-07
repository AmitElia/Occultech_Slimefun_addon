# Occultech - release checklist (v1.0 on ANO)

Started 2026-12-06. Tick items off as they land; add the date and a short note.

**Audience:** Occultech v1.0 is made for **ANO**, the only server running Slimefun on Minecraft 26.2 (Canvas, a Folia
fork, + SlimeFunCore 26.9.48). There is no public release target: no Paper + Slimefun 4 build, no store page, no
public CI build (SlimeFunCore's jar is not public).

## A. Repo and release hygiene
- [ ] Commit the open work (`OcGroup`, `SfcBridge`, `OccultechGroups` group changes) and bring `main` up to `folia-port`.
- [ ] Remove `playit-windows-x86_64-signed.msi` from the repo (third-party installer).
- [ ] Repo size: `git gc` (about 2.6 GB of leftover temp packs) and decide on `docs/art` (~10k files, 6.6 GB packed):
      own repo or Git LFS.
- [ ] README: describe Folia/Canvas + SlimeFunCore, `scripts/setup-folia.ps1`, `run-folia`; drop the Legacy setup.
- [ ] `plugin.yml`: full command usage, check `api-version`.
- [ ] Staff Raid roster: the default `config.yml` lists ANO staff usernames in a public repo. Keep it if staff are fine
      with that; otherwise ship an example roster and hand ANO's roster over separately.
- [ ] LICENSE: the repo is public without one (all rights reserved). Pick one or state it deliberately.
- [ ] Version `1.0.0` (off `-SNAPSHOT`), changelog, git tag, jar handed to ANO.

## B. Boss bug-fix sessions (one dedicated session per boss)
Each session: summon on `run-folia` (and the ANO test server when possible), play the full fight, fix what breaks,
then rerun the self-test. Each boss keeps its notes (problems reported, findings, what changed) in
`docs/boss-fixes/<boss>.md`. Check per boss:
- spawn, carrier hidden, model + animations, movement and gaze;
- every mechanic: telegraph shows before the hit, damage matches `/occultech balance`, no hit without a telegraph;
- adds, hazards and breakable objects spawn on the fight's region and clean up;
- arena leash, anti-pillar, away rules (walk off, death, disconnect), Codex / Banishing Salt end;
- victory: loot, contribution, rewards for offline fighters; defeat and timeout: catalyst rules;
- crash recovery: stop the server mid-fight, fight resumes with saved health; no vanilla loot, no fire, no griefing;
- the combat log reads sensibly in `tools/balance.py`.

| Tier | Boss | Session done | Notes |
|---|---|---|---|
| 0 | Brood Mother | [ ] | fixes in (AI, damage, tracking, animations, egg model take 2: silk cocoon; 2026-12-07 harder: health 400, slam 29%, pounce 26%, faster pace); self-test 647/0 on run-canvas, all Brood Mother checks pass on run-folia; pending: pack push, run-folia deploy of take 2, a played fight. [boss-fixes/brood-mother.md](boss-fixes/brood-mother.md) |
| 0 | Volley | [ ] | harder, same mechanics (health 200, arrow 8 = 15%, faster bursts, shots and wards); self-test 647/0 on run-canvas; pending: a played fight. [boss-fixes/volley.md](boss-fixes/volley.md) |
| 0 | Witch Coven | [ ] | harder, same mechanics (health 100 each, harming 8 = 27%, faster throws, curses and heals); self-test 647/0 on run-canvas; pending: a played fight. [boss-fixes/witch-coven.md](boss-fixes/witch-coven.md) |
| 0 | Mire Monarch (Elder of Ash) - gate | [ ] | |
| 1 | The Unbound | [ ] | |
| 1 | Night Matriarch | [ ] | |
| 1 | Masquerade | [ ] | |
| 1 | Archevoker - gate | [ ] | |
| 2 | Abyssal Warden | [ ] | |
| 2 | Tidebreaker | [ ] | |
| 2 | Blaze Choir | [ ] | |
| 2 | Tempest | [ ] | |
| 2 | Drowned Elder - gate | [ ] | |
| 3 | Hollow Warlord | [ ] | |
| 3 | Heartwood Horror | [ ] | |
| 3 | Dread Riders | [ ] | |
| 3 | Corrupted Colossus | [ ] | |
| 3 | Doppelganger | [ ] | |
| 3 | Gallus, the Ancestor - final | [ ] | played fight still pending |
| event | Staff Raid (Act 1 + Council) | [ ] | Chlo's flying kidnap seat needs a real client |

## C. Server-ready on ANO
- [ ] Multi-client test (`docs/folia-readiness.md`, "Needs the real server"): real cargo and Networks transfers;
      placing and breaking every block by hand; two fights at once on two regions plus a refused third summon; shrine
      and Nexus across a region border; death, quit and rejoin mid-fight; Nexo skins mode; per-player gear loops;
      guide icons.
- [ ] Nexo hookup (`docs/nexo-migration.md`): pack delivery (Nexo hand-off vs self-hosted; rebuild the jar after
      publishing the pack or the sha1 drops it).
- [ ] Block state collisions: our note-block / chorus / tripwire states (`tools/art/block_states.json`) must not overlap
      the states Nexo hands out on ANO.
- [ ] ANO server settings: the `disable-noteblock-updates`, `disable-chorus-plant-updates`,
      `disable-tripwire-updates` flags (or Canvas's equivalent).
- [ ] MythicMobs + BetterModel on ANO production: confirm both are installed (Mythic was missing on the test server);
      if not, check every boss on the vanilla fallback bodies.
- [ ] Performance: spark profile on Canvas with several fights, shrines and machines running.
- [ ] Content freeze: lock the tiers in `docs/scope.md` (still DRAFT; 82 items vs ~100 target); measure real
      InfinityExpansion2 gear for tier 3 balance.
- [ ] Upgrade/uninstall notes for ANO admins: block data lives in chunk PDC (removing the plugin leaves bare note
      blocks); research ids never change; pinned to SlimeFunCore 26.9.48, so retest after a SlimeFunCore update.
- [ ] Short admin guide: install order, config keys, `/occultech` commands, how to run the Staff Raid.
