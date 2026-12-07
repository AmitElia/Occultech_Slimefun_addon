# Witch Coven - bug-fix session

Part of the release checklist (`docs/release-checklist.md`, section B). Tier 0 mini-boss, three Mythic + BetterModel
bodies (`boss/tier0/WitchCoven.java`, `src/main/mythic/Mobs/WitchCoven.yml`).

## Problems reported (2026-12-07)
1. Damage is underwhelming.
2. It needs to be more difficult.
3. Don't change any of the mechanics.

## Done (2026-12-07)
Only numbers changed; the rotating roles, the heal, the curse mark and the thrown potion work as before. The clip
leads (rotation, heal, throw) and the curse's 1 s warning are unchanged: the clips are timed to them.

| What | Was | Now |
|---|---|---|
| Health per sister (Mythic `Health` x3, vanilla body) | 80 | 100 |
| Potion of Harming damage (share, pierces armor) | 6 (20%) | 8 (27%) |
| Bomber throws | every 80 ticks | every 60 (the throw clip is 26) |
| Curser marks | every 100 ticks | every 80 |
| Curse: Weakness / Slowness on whoever stays on the mark | 100 / 60 ticks | 140 / 80 |
| Healer heals the most wounded sister (10%) | every 80 ticks | every 70 |

`/occultech balance`: Potion of Harming 27% in the 12-30% band. Unit tests 79/0. Self-test on `run-canvas`: 647 passed, 0 failed.

## Tier 0 band
Harming is near the band's top. More needs a wider tier 0 band: see the proposal in `brood-mother.md` (Harming 10 = 34%).
