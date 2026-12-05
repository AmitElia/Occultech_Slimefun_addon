# Gallus, the Ancestor (model 1): revision r1, the eggshell hat and hat_off

After the session 7 review, two things were changed:
- **The hat** didn't look like a broken eggshell.
- **The hat_off animation** looked goofy.

**What's here:**
- [hat_sheet.png](hat_sheet.png) shows the new hat from the front, the side, the back, from about 10 blocks, and
  cracked. It's made by `python bosses/ancestor_hat_review.py`.
- The new [hat_off.gif](../s7_animation/lit/hat_off.gif) is in session 7's folder. All the session 7 GIFs were
  re-rendered with the new hat.

## The hat

**Why the first one failed:** it was a squat, saturated amber box with an even row of small teeth, which reads as a gold
crown.

**What reads as "broken eggshell":**
- **An egg's top:** a wide shell over the crown (30 x 26 texels, wider than the 24 x 18 head, like a cap), tapering in
  three chamfered masses to the tip. Its proportions come from the fossil egg's own top half.
- **A clean zigzag break:** each tooth is a square turned 45 degrees and half buried in the wall, so it hangs as a
  true triangle. The teeth vary in size:
  - small over the eyes, so the vanilla eyes stay clear;
  - bigger down the sides and the back.

  Their slanted edges and the shell's underside are painted as the pale inside, which shows the shell's thickness.
- **A brown hen's egg:** light tan with fine freckles. It's the chicken's own egg, and it stands apart from the white
  head.

**What I tried and rejected on the way:**

| Try | Why it was rejected |
|---|---|
| Sage green | Read as jelly. |
| Duck-egg blue | Read as a metal helmet. |
| Pure white | Merges into the white head; a chef's hat from 10 blocks. |
| Dark brown with long shards | Read as a haircut. |
| Many thin steps | A beehive. |
| 45-degree corner plates | Strips that read as hair. |
| Sloped panels | A knight's helmet. |

**The cracked twin:** the cracked hat (`hat_cracked`, swapped in at the first warning hit) has a zigzag crack down its
front and two teeth missing.

**Cost:** the draw cost is unchanged at 88 displays. Every hat cube sits on a free angle (0 or 45 degrees).

**A review fix: game shading.** The Blender review lights aim at the floor, so a part 9 blocks up is lit from below
and its tops render dark. That made every hat try look like a stacked cake.
- `bosses/ancestor_gameview.py` now renders the way the game does: unlit, each face darkened by its direction (up 1.0,
  north and south 0.8, east and west 0.6, down 0.5).
- The hat sheet uses it.

## hat_off

**Why the first one failed:** the hat floated up in the head's own frame and spun one and a half times, and the bird
reached for its bald head with arms too short to get there.

**Now it has weight.** The clip runs 1.9 s.
- **The hat's flight:** the blow (from its right) knocks the hat off at 0.08 s. From there the hat moves in world
  space:
  - it follows a real arc, under Minecraft's gravity (32 blocks a second squared);
  - it's thrown up and off to the bird's left;
  - it tumbles half a turn forward along its flight, so it lands upside down on its dome, about 7 blocks away;
  - it bounces twice, slides a little and rocks to rest.

  The script turns the world path into keys on the `hat` bone, against the head's motion each frame.
- **The bird:**
  - the head snaps aside, the jaw drops, the body staggers;
  - it follows the hat with its eyes, up and then all the way down;
  - it lowers its head and glares at the hat, with two indignant beak clacks;
  - it shakes it off.
- **The Rider:** he ducks, then turns to watch the hat land.

**The hat after the clip:** it ends resting on the floor. Mythic hides it there, or leaves it a few seconds as a prop.

## Not changed

**The fossil egg:** the arrival prop is still amber.
- I tried repainting it as the hat's brown shell, but on its stacked shape it looked like cardboard.
- Matching it to the hat needs its own geometry pass, with the same zigzag break.

## Checks

- **Server b:** it rebuilt the pack with the new hat and loaded all 15 clips with no BetterModel errors.
- **The feet:** they stay on the floor in every clip.
- **The hat:** it rests on the floor at the end of hat_off.
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_ancestor_rig hat_off`.
