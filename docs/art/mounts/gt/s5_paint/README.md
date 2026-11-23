# GT convertible, session 5: paint

Made by `python tools/art/mounts/gt_s5.py`, on session 4's layout (one 1024 x 1024 atlas, 48 texels a block).
- **Sheets:**
  - [sheet.png](sheet.png): nine views.
  - **Current:** [ingame_round2.png](ingame_round2.png) (the front in the real client, after round 3 below) and
    [lamp_closeups.png](lamp_closeups.png) (the lamp and grille close up).
  - **Earlier rounds:** [ingame.png](ingame.png) and [ingame_angles.png](ingame_angles.png).
  - **Full shots:** [ingame/](ingame/).
- **Atlas:** [gt_mount_rig.png](gt_mount_rig.png). **Numbers:** [report.json](report.json).
- **Review model:** `gt_mount_rig.bbmodel`, also in `run-mythic-b/plugins/BetterModel/models`.

## The colour (the user's photo: an M8 Competition in Isle of Man Green)

| Part | Paint |
|---|---|
| body | deep metallic green: shade (2, 40, 36), base (14, 116, 84), light (132, 214, 172), with a faint flake |
| kidney surround and slats, gill bar, mirror caps, intake blades | gloss black |
| intakes and the lower intake | black honeycomb |
| splitter, spoiler lip, diffuser | carbon twill |
| wheels | bronze, ten spokes, a lit lip, a gloss-black centre cap |
| tailpipes | dark chrome |
| lights | white day lights in segments; dark lenses with round reflector bowls; the blue accent; red bars in smoked housings |
| interior | tan leather with dashed seams; black dash, floor and tonneau |
| glass | see-through, with a tinted band along the top |

- **Panel lines:** the doors' cuts, the clamshell hood's shut lines along the fenders, and the boot lid.
- **Badges:** no BMW marks. Our own small emblem (a silver ring, a dark disc and a gold point) sits on the nose
  above the kidneys and on the boot above the plate.
- **Shading:** the game shades by face direction, so the paint holds only the form. Tops are a step lighter,
  undersides darker and the sill a step darker. There are no lit edges on the body, because on the curved skin they
  streaked.

## Shape changes this session (the user's notes)

1. **Bigger headlights, running round the sides:** first round.
   - The lamp runs deep by the grille out to the corner, then back along the fender (`HEAD_WRAP`, now 0.34 m) to a
     point under the shoulder.
   - It has two modules, each on its own flat plane, with one continuous day-light brow across both and a leg down
     each module's inner edge.
2. **"Some parts are clipping through the vents, grilles and headlights; the headlights need to be larger and a bit
   higher":**
   - **The face skin is cut round every detail.** A face cell wholly under a detail is left out, because the detail
     covers the hole. A cell along a detail's edge is halved twice, and the pieces still touching the detail sit 3 cm
     back (`RECESS`), so nothing can poke through. The same is done at the rear for the taillights, plate, diffuser
     and reflectors.
   - **Every flat detail sits 1 cm further out** (`LIFT`). The texel snap and the flicker nudges move parts by a few
     millimetres, enough to sink a mesh sitting 4 mm off the face.
   - **The headlights are larger and higher:** 15 cm deep by the grille, with their top up under the hood edge
     (0.657 m, about 3 cm higher).
   - **The taillights are split into two flat halves,** like the headlights. One plane across the whole lamp let the
     skin cover its inner end.
3. **"The headlights still show green parts on the sides; the grille should have the iconic kidney shape", then "the
   headlights are not connected properly":**
   - **The headlight is one continuous lamp.** It's a ribbon of nine segments laid on the body itself: five across
     the face, one round the corner, and four back along the fender to a point under the shoulder. Each segment
     shares its edges with the next.
     - The corner sample is the one point where the face's outline meets the side, so the face and side parts join
       exactly.
     - The white brow, the legs and the blue accent ride on the segments' own planes, one turn a segment.
   - **The side skin isn't cut:** the lamp follows the side's own surface 1.4 cm out, so the skin can't reach it.
     Cutting the side skin had broken the hood corner into small scales.
   - **The kidney outline (`_kidney`):** a rounded trapezoid, wider at the bottom. Its outer corners are rounded hard,
     the bottom one hardest. The inner edges are straight and close to the twin's, behind one thin bar. The slats are
     cut to the outline.
   - **The nose has denser cross-sections** (eight within 0.4 m), and every section has one more point on the
     shoulder's roll.
- **Cost:** 1452 cubes and 179 displays (149 at session 3): each lamp is nine segments a side, each taillight two
  halves. The atlas still fits in 1024 x 1024.

## In game (server b, 2026-11-22)

- **Build:** builds clean.
- **In the client:**
  - the green reads as a deep jade, a touch lighter in the game's flat light than in the photo;
  - the black kidneys with their slats, the honeycomb intakes, the carbon splitter and diffuser and the bronze
    spoked wheels all read;
  - the headlights show their white brow and blue accent, and wrap onto the fenders.
- **The offline renders draw the rims wrong:** two of the four rim bars show black. In game all four show the spokes,
  so it's a render-only fault.

## Still open

- **Hood corners:** some faceting remains where the hood rolls over the front corners, above the lamps. It's softer
  in game than in the offline renders.
- **Number plate:** the plate recess is blank (no real number plate).
- **Interior:** the photo doesn't show it. It stays tan and black.
- **Earlier session pages:** sessions 2-4 describe the car before these changes. Their scripts rebuild the current
  shape if run again.
