# Corrupted Colossus, session 1: three concepts

Made by `python tools/art/bosses/colossus_concepts.py`. Sheets: [compare.png](compare.png) (the three side by side),
[take_A.png](take_A.png), [take_B.png](take_B.png), [take_C.png](take_C.png): standing and the slam's rear-up, each
from three-quarter, front and side silhouettes, a player's eye, behind, and the head.

**What all three keep:**
- **Head:** vanilla's iron golem head, exactly, at 2x: the cranium is 8x10x8 and the nose 2x4x2 on the lower face,
  read from `IronGolemModel` in the 26.2 client.
- **Size:** about 5 blocks, the fight's golem at scale 1.8. The hitbox stays the golem's.
- **The draft is set aside:** none of the earlier concept in `boss-visual-overhaul.md` comes back here (the organ and
  furnace body, the pumped caged heart, the purple crystal).

| Take | Idea | Silhouette | The slam | Accent |
|---|---|---|---|---|
| **A, the Marionette** | A dead golem worked like a puppet: a floating control cross of minecart rails with a rune-lit hub and a crank. Glowing strings run to its head, wrists, back and knees. | A slack body under a wide cross, about 9 blocks with the rig | The cross hauls it into the air, then lets it drop | Hollow cyan strings and runes |
| **B, the Wired Brute** | A knuckle-walking, gorilla-built golem whose back is opened into a redstone circuit. Torches stand along the spine like dorsal spines, there's a giant comparator on its shoulders (the Corrupted Circuit's look), and redstone runs down its arms. | Low, wide and hunched, with spines | It rears onto its legs with both fists locked overhead | Redstone red |
| **C, the Anvil Titan** | An upright, top-heavy golem whose hands were replaced by anvils, chained on. Its chest is an iron-bars cage around the golem's poppy, grown into a wither rose. | A V-shaped chest on columns, an anvil at each hand | Both anvils raised overhead | The rose's crimson |

**Open points:**
- **B's slam pose:** the upright torso reads thin from the front, because the raised arms hide the shoulders.
- **A's rig:** it doubles the height. In game it would have no hitbox and would only follow the body.

## Take 2: the Wired Brute rebuilt

The user's notes on B: keep the knuckle-walking gorilla and the open back, and improve the back the most. The face
stays vanilla's, but in netherite, copper and redstone. Purple sculk and cracks replace the flower. The hands become
gorilla fists, and redstone runs all over the body. Made by `python tools/art/bosses/colossus_take2.py`; sheet:
[s1_take2/sheet.png](../s1_take2/sheet.png).

- **Body:** a gorilla build. The shoulders are the highest point and the back slopes to small hips. The arms are
  longer than the legs, with forearms that taper to the wrist. The chest has pectorals, and the head hangs low and
  forward on a neck. About 5.5 blocks tall at the hump and 6.5 wide across the fists. After the user's note "a little too fat", the torso is about a fifth slimmer: a 44-wide ribcage, 52 at the shoulder yoke, and the arms set closer in.
- **Face:** vanilla's golem head at 2x, in netherite. The nose and brow are copper and the eyes redstone, with redstone
  veins down the cheeks and a short copper crest. A purple crack runs across the forehead and sculk grows on the
  left temple.
- **Fists:** gorilla knuckle-walking fists, 24 wide:
  - the back of the hand stands upright;
  - four knuckles sit in front, with copper caps;
  - the fingers fold back under the palm;
  - the thumb curls on the inside.
- **The back:** torn open. Eighteen netherite shell plates ring an oval hole, each bent outward at its own angle.
  Inside, on two levels:
  - a spine of four observers rising toward the shoulders, a torch on each;
  - a redstone-block core in a copper cage, half in the hump;
  - a sticky piston thrust up out of the hole, and a retracted one;
  - a raised step with two repeaters and a comparator;
  - a copper bulb, two lamps, and dust running between them;
  - torches on four shell plates, forming the dorsal row in the silhouette.
- **Circuits everywhere:**
  - copper conduits from the core over each shoulder into the arm, and from the hips down the thighs;
  - copper bulbs on the shoulders;
  - repeater bracers on the forearms;
  - copper sleeves at the elbows, wrists and knees;
  - dust down the arms and legs;
  - a lamp in the chest.
- **Corruption:** purple-spotted sculk patches with sensor tendrils, on the left shoulder, the right flank, the left
  thigh, the temple and the hip end of the hole. Glowing purple cracks run across the ribs, the hump, the flank and
  the right arm.
- **The slam:** it rears up onto its legs, both fists locked overhead and set back so the face stays clear.
