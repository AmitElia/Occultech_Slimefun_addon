# Volley - bug-fix session

Part of the release checklist (`docs/release-checklist.md`, section B). Tier 0 mini-boss, Mythic + BetterModel body
(`boss/tier0/Volley.java`, `src/main/mythic/Mobs/Volley.yml`).

## Problems reported (2026-12-07)
1. Damage is underwhelming.
2. It needs to be more difficult.
3. Don't change any of the mechanics.

## Done (2026-12-07)
Only numbers changed; the burst (5 arrows cycling slowness, poison and spectral), the single shots and the wards work
as before. Telegraph (`VOLLEY_WARNING`, 1 s) unchanged: the burst clip is timed to it.

| What | Was | Now |
|---|---|---|
| Health (Mythic `Health`, vanilla body) | 160 | 200 |
| Arrow damage (share) | 6 (11%) | 8 (15%); a full burst ~75% if every arrow lands |
| Burst | every 120 ticks | every 100 |
| Single shots between bursts | every 40 ticks | every 30 (the shot clip is 18) |
| Ward crystals (70% less damage taken while up) | every 300 ticks | every 240 |

`/occultech balance`: Arrow 15% in the 8-18% band. Unit tests 79/0. Self-test on `run-canvas`: 647 passed, 0 failed.

## Tier 0 band
Arrow is 3 points under the band's top. More than that needs a wider tier 0 band: see the proposal in
`brood-mother.md` (Arrow 10 = 20%).
