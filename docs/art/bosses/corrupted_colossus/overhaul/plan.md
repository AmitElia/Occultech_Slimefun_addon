# Corrupted Colossus redesign plan

The fight and its name stay as they are (`boss/tier3/CorruptedColossus.java`): the shockwave slam, three repairing
pylons, and the overload below 30%. Only the look is new.

## Direction (locked 2026-11-21): the Wired Brute

Session 1 offered three takes: the Marionette, the Wired Brute and the Anvil Titan
([s1_concepts](s1_concepts/README.md)). The user picked the Wired Brute and asked for it rebuilt. The rebuilt version
(take 2, `tools/art/bosses/colossus_take2.py`, [s1_take2/sheet.png](s1_take2/sheet.png)) was slimmed once and then
locked.

- **Body:** a knuckle-walking gorilla, slimmed after "a little too fat". The shoulders are the highest point, the
  arms are long with heavy forearms, the hips are small, and the head hangs low and forward.
- **Face:** vanilla's iron golem head at 2x, in netherite, with copper (nose, brow, crest) and redstone (eyes, cheek
  veins).
- **Hands:** big gorilla fists. Four knuckles with copper caps, the folded fingers on the ground, and the thumb on the
  inside.
- **The back, the centrepiece:** torn open. A ring of netherite shell plates is bent outward, with the machine inside on
  two levels:
  - an observer spine with torches;
  - a redstone-block core in a copper cage;
  - sticky pistons, repeaters, a comparator, a copper bulb, lamps and dust;
  - torches on the rim, forming the dorsal row.
- **Circuits all over:**
  - copper conduits from the core over the shoulders into the arms, and down the thighs;
  - copper bulbs on the shoulders and repeater bracers on the forearms;
  - copper sleeves at the joints, dust down every limb, and a lamp in the chest.
- **Corruption:** purple-spotted sculk patches with sensor tendrils, and glowing purple cracks. No flower.

## Direction change (2026-11-21, at session 5)

The shape and silhouette stay. The colouring changes:
- **Iron:** vanilla iron, not netherite and copper.
- **Corruption:** redstone glowing cracks, not purple sculk.
- **The back:** a V8 engine with pistons that pump.
- **The head:** an iron mane round the head and neck.

## Sessions

| # | Session | Status |
|---|---|---|
| 1 | Concept and silhouette | locked 2026-11-21: take 2, the Wired Brute |
| 2 | Design lock and blockout | approved 2026-11-21: one rig, 16 bones, 7 key poses ([s2_design](s2_design/README.md)) |
| 3 | Rig and pose test | approved 2026-11-21: 100 displays (from 169), 9 glow bones, built by BetterModel on server b ([s3_rig](s3_rig/README.md)) |
| 4 | UV and material zones | approved 2026-11-21 after a rework (detail as painted decals): one 512 x 1024 atlas, vanilla's golem face in netherite, purple sculk ([s4_uv](s4_uv/README.md)) |
| 5 | Texture painting | first pass rejected 2026-11-21 (colouring); redone: vanilla iron, redstone glowing cracks, a V8 engine on the back, an iron mane ([s5_paint](s5_paint/README.md)); approved 2026-11-21 after the stack and lamp fixes |
| 6 | Variants and readability | shown 2026-11-21: neutral red glows tinted calm / tell (hot yellow) / overload (orange) / dead; the lamps on their own bones ([s6_variants](s6_variants/README.md)); approved 2026-11-21 |
| 7 | Animation | approved 2026-11-21: eight clips with a running V8 (eight pumping pistons) ([s7_animation](s7_animation/README.md)) |
| 8 | Pack and in-game review | shipped 2026-11-21: Mythic body on an invisible iron golem, the slam and the haymaker on their contacts, tints per state; pack sha1 dc544430; self-test 585/0 ([s8_ship](s8_ship/README.md)); the in-game sign-off is pending |
