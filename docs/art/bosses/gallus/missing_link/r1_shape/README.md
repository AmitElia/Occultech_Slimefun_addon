# Gallus, the Missing Link (model 2): revision r1, the underside, the neck and the wings

After the session 5 review, three things were rebuilt:
- **The underside and the neck** looked odd. They needed to be continuous and readable.
- **The wings** were too straight.

The fix is in the design itself (`missing_link_s2.py`), so sessions 3 to 5 were rebuilt on top of it: the rig, the UVs
and the paint are all current.

- **Before and after:** [before_after.png](before_after.png), in game shading. The "before" underside shot is black
  because its camera sat below the floor. The "after" row lifts the bird higher.
- **Close-ups:** made by `python bosses/missing_link_closeups.py <folder>`.
- **The painted model:** [../s5_paint/sheet.png](../s5_paint/sheet.png). The poses are in
  [../s3_rig/poses.png](../s3_rig/poses.png).

## What changed

**The body: one streamlined fuselage.** It was a torso, a chest and a belly slab, each a chamfered mass with 45-degree
corner plates, plus thigh blocks and dangling legs. From below it read as a pile of parts.
- **The masses:** it's now a deep chest tapering through the middle and the rump to the tail.
- **The construction:** each mass is two crossed plain boxes, a rounded section with no rotated plates. The plates
  broke the surface into strips and cost displays.
- **The underline:** a rounded keel runs under the body. A 45-degree chamfer rounds the breast, and a 22.5-degree slope
  carries the belly up into the tail, so the outline curves from every side.
- **The legs:** tucked flush under the rump, the shin and foot laid back along the tail, the way a flying bird carries
  them.
- **The belly:** a pale cream that blends into the white. This pair is left out of the value check on purpose.

**The neck: an S of one cross-section.** It was a chain of chamfered prisms of shrinking size, which broke into
facets, stepped into the body and left a gap under the head.
- It now rises out of the chest at 45 degrees, then runs forward at 22.5 into the back of the head.
- Both segments share the same 16 x 16 rounded section.
- A collar of feathers covers the joint with the body.

**The wings: a bent arm, a curved trailing edge.** The arm was a straight bar along x, with evenly spaced slats behind
it and a hard rectangle of coverts.
- **The arm:** the upper arm now swings 22.5 degrees forward, the forearm runs straight out, and the hand sweeps 22.5
  degrees back. The leading edge arcs like a real wing.
- **The flight feathers:** they lengthen smoothly from the body (28) to the wrist (46), then fan round the tip at 22.5
  and 45 degrees. The trailing edge has a bird's curve, with a rounded, slotted tip.
- **The coverts:** they follow each arm bone, so the white of the wing's top runs in an arc too.

## Checks

- **Draw cost:** 34 displays, down from 38. The crossed boxes are cheaper than the chamfer plates.
- **Clean build:** 201 cubes, no flicker pairs, no long-cube splits, no half-clear texels. The value check passes
  (feather/belly excepted on purpose).
- **Poses:** all ten still hold. The feet and the head clear the floor in the floor poses.
- **In BetterModel:** server b rebuilt the pack with no errors or warnings.
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_missing_link_rig
  glide` or `swoop`.
