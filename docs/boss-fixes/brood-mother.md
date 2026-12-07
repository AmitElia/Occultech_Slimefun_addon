# Brood Mother - bug-fix session

Part of the release checklist (`docs/release-checklist.md`, section B). Tier 0 mini-boss, Mythic + BetterModel body.

## Problems reported (2026-12-06)
1. **Too slow and docile.** Even for tier 0 she must hit harder and act faster.
2. **Poor tracking.** She doesn't follow the players in the arena well, even in survival. She should track her target
   and face what she attacks.
3. **Animations.** Good, but they should be more realistic and dynamic, and show character.
4. **Egg sacs need their own model,** the way Volley's ward got the amethyst crystal model.

## What the code does today (read 2026-12-06)
- `boss/tier0/BroodMother.java` (192 lines):
  - Bite: 8 melee, untelegraphed. Spiderling bite: 4.
  - Egg sacs every 240 ticks (2 sacs, hatch after 120 ticks, 3 cave spiders each).
  - Web zone every 200 ticks (30-tick warning, slowness II while inside).
  - Pounce every 160 ticks, only at the nearest player and only if that player is more than 5 blocks away.
  - Between attacks she has no logic of her own: the vanilla spider AI walks and bites.
    - `move()` only turns her during the pounce crouch and leap. `face()` is never used otherwise.
- Mythic body: `src/main/mythic/Mobs/BroodMother.yml` (MovementSpeed 0.37, FollowRange 32,
  `bodyrotation{mh=30;mnh=-30}`, bite clip on `~onAttack`) and `src/main/mythic/Skills/BroodMother.yml` (pounce, web,
  egg_sac, snuff clips; candle flames go out at 75/50/25%).
- Egg sacs: `fight.spawnObject(at, Material.SNIFFER_EGG, 1.3F, 3, ...)`, a plain block display with no model.
  Volley's ward uses the model overload: `spawnObject(at, "occultech_volley_ward", Material.AMETHYST_CLUSTER, ...)`.
  It was built by `tools/art/bosses/volley_ward_s1.py` / `volley_ward_s2.py` and shipped by `volley_ship.py`
  (see also `MythicPackInstaller`, `SelfTest`).
- Model and art: `src/main/models/occultech_brood_mother.bbmodel`, built by `tools/art/bosses/brood_s1..s7.py` +
  `brood_ship.py`.

## Leads to check first
- **Vanilla spiders turn neutral in bright light.** A daytime or well-lit arena may be why she "loses interest". Her
  target should be chosen and kept by the behavior (like the other scripted bosses), not left to vanilla targeting.
- Facing: drive her yaw toward the current target every tick in `move()` (scripted movement belongs there, decisions
  in `tick()`), and turn her before each bite, web cast and pounce.
- Pace and damage: shorter intervals, pounces at any range (a short lunge up close), a telegraphed heavy attack. Check
  every number against the tier 0 rules in `docs/scope.md` (8-18% HP per hit, 12-30% for a big telegraphed one) with
  `/occultech balance`.
- Follow the art rules in memory: boss animation craft (curves + lit GIF review), the boss ship checklist, and
  `docs/art/REFERENCES.md` / `STYLE.md`.

## Done (2026-12-06)

### 1-2. AI: pace, damage, tracking, facing (`boss/tier0/BroodMother.java`)
Cause confirmed: between attacks she ran on vanilla spider AI, which drops its target in light (daytime arenas) and
only bites from the small carrier's reach, so the 8-block model rarely landed a hit.
- Scripted hunter: her vanilla goals are removed (Java `removeAllGoals` + Mythic `AIGoalSelectors: clear`). She picks
  her prey (nearest hunted player: survival/adventure, in the arena), keeps it for at least 3 s, trades it for someone
  5+ blocks nearer, or for whoever hurts her while her prey is out of reach. `tick()` paths her to it (stopping at
  2.8 blocks); `move()` turns her body to it every tick (24 deg/tick, faster while standing) and points her head
  (`lookAt`, the model's `hi_head`).
- Speed: chase at 1.0 x 0.37 = about 5.9 blocks/s (Minecraft mob physics: 2.16 x speed^2 blocks a tick), a
  sprinting player's pace; 6.9 blocks/s when frenzied. (1.15 would have been 7.8 blocks/s, too fast to kite.)
- Attacks, chosen by range when she is free:
  - Bite (9, melee, 18%): from her own jaws (4 blocks from her centre, within 75 deg of her facing), every 1.25 s
    (1.0 s frenzied); the 0.25 s rear-back of the clip is the tell. `vanillaMelee()` is off.
  - Fang Slam (new, 12, area, telegraphed, 26%): up close; a 120-deg, 5.5-block sector warning for 1.25 s while she
    rears up, then she slams her front legs down; knockback. Every 7 s.
  - Pounce (now 10, area, telegraphed, 20%): 6-16 blocks; a 1 s crouch over a DIVE mark under her prey, then a
    scripted 0.9 s arc that lands on the mark (dodge by leaving it), knockback. Every 6 s.
  - Web zone every 8 s (was 10 s); egg sacs unchanged in pace, one is laid from her abdomen.
  - Frenzy below 40%: a shriek, faster chase and bites.
- Spiderlings (cave spiders) also go neutral in light: they get the nearest hunted player back every step.
- `/occultech balance` (Canvas test server, Normal): Bite 18%, Fang slam 26%, Pounce 20%, Spiderling 7% - all in band.

### 3. Animations (`tools/art/bosses/brood_s9.py`, lit GIFs `brood_gif.py` -> `docs/art/bosses/brood_mother/fixes/lit/`)
Authored as motion, sampled at 20 fps into linear keys (the preview is what BetterModel plays): a leg IK keeps planted
feet planted while the body rears, crouches and sways (worst miss 0.2 texels); a spring drives the abdomen's
follow-through; the head lifts automatically so the jaws never go through the floor. New walk sized to her real
speed (0.45 s tetrapod stride with a ripple, no foot skating at 5.9 b/s); idle with weight shifts, re-plants,
air-tasting, head snaps, grooming; bite with a worrying head shake; new `slam` and `frenzy` clips; pounce retimed to
the scripted arc (crouch 0-1.0 s, air 1.0-1.9 s, land, recover by 2.4 s); spawn unfolds rear to front; death spasms,
curls and twitches. Mythic: `BROOD_MOTHER_BITE`, `_SLAM_PREPARE`, `_FRENZY`; the old `~onAttack` bite is gone.

### 4. Egg sac model (`tools/art/bosses/brood_egg.py` -> `occultech_brood_egg`)
Take 1 (a silk teardrop on a wax puddle with a lit candle, level silk rings, eye cubes on its sides) was rejected on
2026-12-07: it read as a birthday cake and the red eyes stuck out of the silk in the wrong places. Take 2, the
"cocoon" (picked over a nodding two-mass egg): one upright bevelled silk mass on a cut-out orb web on the floor, two
small sacs fused to its foot, and two silk threads a side pinning it down (`shard_0`, `shard_1`: hit 1 snaps one
side's threads, hit 2 the other's, hit 3 plays `shatter`). The spiderlings are painted into the silk itself, a dark
curled body and a pair of red eyes on each outward face, so nothing floats. The threads sit directly in the shard
bones: BetterModel hides a bone but not its children. `quiver` plays for the last 2 s before hatching, `hatch` as it
sags open. `BossFight.FightObject.sounds(...)` gives it egg sounds instead of amethyst. Installed by
`MythicPackInstaller`; the self-test checks it is drawn and stands on the floor. No flicker pairs (bev edge pieces get
their own end planes), no half-clear texels.

### Ship and tests
- `brood_ship.py` ships the new clips and the egg; pack rebuilt with BetterModel's build (+27 egg files, sample
  models filtered), published to the local pack clone (take 1: sha1 cb98d020; take 2: sha1 ab663980, **not pushed**), jar rebuilt after the pack.
- Unit tests 79/0. Self-test on `run-canvas` (the Canvas copy): 647 passed, 0 failed, including the new egg checks
  (take 1, and again with take 2 on 2026-12-07).
  On `run-folia` (the played world): 641 passed, 5 failed. Every Brood Mother check passes; the 5 failures (ghost
  shrine spot holds white concrete, Drowned Elder glide-back, Guardian Eye beam) already showed in that world earlier the
  same day before these changes, so they come from its state, not from this fix.
- Not yet seen in a real client: the fight played end to end (tracking, bites, slam, pounce landing), the clips and
  the egg in game.

## Harder, same mechanics (2026-12-07)
Reported: "damage is underwhelming", "needs to be more difficult", "don't change any of the mechanics". Only numbers
changed; no attack added, removed or reworked. Telegraph lengths stay: the slam lands and the pounce launches on
their clips' frames (1.25 s, 1.0 s).

| What | Was | Now |
|---|---|---|
| Health (Mythic `Health`, vanilla body) | 320 | 400 |
| Fang slam damage (share) | 12 (26%) | 13 (29%) |
| Pounce damage (share) | 10 (20%) | 12 (26%) |
| Spiderling bite (share) / spiderling health | 4 (7%) / 12 | 5 (9%) / 16 |
| Bite (share) | 9 (18%) | 9 (18%), already at the band's top |
| Bite cooldown (frenzied) | 25 (20) ticks | 20 (16) |
| Fang slam cooldown | 140 | 110 |
| Pounce cooldown | 120 | 100 |
| Egg sacs | every 240 | every 200 |
| Web zone | every 160 | every 130 (webs last 160, so two can overlap) |

`/occultech balance`: all four in band (151 attacks graded, 0 outside). Unit tests 79/0. Self-test on `run-canvas`: 647 passed, 0 failed.

## Tier 0 band (proposal, not applied)
Graded against the tier 0 kit (iron, Protection II, Normal), the hardest hits are now at the top of their bands:
Bite 18% (band 8-18%), Fang slam 29% (12-30%), Potion of Harming 27% (12-30%). Any more damage per hit needs a wider
tier 0 band. If the user wants that, a proposal: melee/projectile **10-22%**, telegraphed **15-35%**, adds 3-12%. Under it
the next step would be Bite 11 (22%), Fang slam 15 (35%), Pounce 14 (32%), Arrow 10 (20%), Harming 10 (34%).

