# Doppelganger, session 1: three takes

Made by `python tools/art/bosses/doppel_concepts.py`.

**Sheets:**
- [compare.png](compare.png): every take, frame by frame;
- [take_A.png](take_A.png), [take_B.png](take_B.png), [take_C.png](take_C.png): one take each.

**Each take is told in six frames:**
1. the descent, during which it can't be hurt;
2. the touchdown, where it takes your face;
3. the fight, showing its tell;
4. the dark echo;
5. the reflection;
6. the shattered mirror.

**What the renders show:**
- The teal-shirted player stands in for any copied skin. The copy and the real player look the same on purpose.
- Colours are flat. Transparent parts are glass.

| | A, the Looking-Glass | B, the Cut Strings | C, Shadow Play |
|---|---|---|---|
| **Strings come from** | A gilt mirror hanging face down, 7.5 blocks up | Thin air: glowing strings fade out a few blocks up | Two huge bone-white hands reaching out of a rift |
| **Descent** | A wooden artist's mannequin is lowered out of the glass, limp, its head lolling | A blank grey figure spirals slowly down, arms spread | The hands lower the wooden mannequin on ten strings, one per fingertip |
| **Touchdown** | The strings go slack and pull back up. Your skin pours over it from the head down. | It lands on one toe. The strings snap one by one and whip away. Your skin develops over it like a photograph. | A palm sweeps down over its face and leaves your face behind |
| **In the fight** | The mirror stays overhead and tilts to face its prey | No prop. Before each blow, a flash of string yanks its wrist up (the tell). | The hands hover behind it. Their fingers are the tells: a fist before a blow, a flick before arrows. |
| **The dark echo** | The mirror turns black. An ink copy drops out of it on one string and is dragged along your path, limp, toes scraping, leaving ink drips. | An ink copy with violet eyes runs your path, leaving a trail of fading afterimages: a gallery of your own past poses. | A flat shadow cut-out of you, on two rods, slid along your path by one hand. Seen edge-on it vanishes. |
| **Reflection** | The mirror drops and stands behind it, and the Doppelganger turns to glass | A shell of glass shards locks round it | The hands cup it, and it turns to glass |
| **Shattered mirror** | The mirror bursts. A shard lands behind each player, and their reflection climbs out of it. | The shell bursts, and the shards fly to each player and assemble a glass copy behind them | The hands clap, and the glass rains down onto everyone |
| **Death (not drawn)** | Strings drop from the empty frame and haul it up, limp, into the frame | Cracks spread over it, then strings reach down from nowhere and pull it up limb by limb | The hands let go. It crumples into a heap as they sink back into the rift. |

**Weighing them:**
- **A** has one big, readable prop: it marks where the boss is and gives a tell from across the arena. The cost is a
  large model overhead all fight.
- **B** has the most effects and the cleanest silhouette: no prop, so the copy stays most convincing, and the
  afterimage echo is the most readable trail of where you have been. Its tells live on the body, so they are small.
- **C** is the most theatrical and adds a second "character" (the puppeteer). The hands are big tells but can cover
  the fight. They are also the most expensive in displays.

**Shared rules:**
- **The descent:** about 4 to 5 s. No damage counts and it makes no attacks.
- **The echo's damage** stays where it is: on the runner only. Afterimages, drips and rods are just visuals.
- **The floor path** keeps its marking (it stays the brightest warning).
- **Glass reflections** keep each player's own skin under the glass tint.
