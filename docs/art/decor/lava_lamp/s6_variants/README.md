# Lava lamp, session 6: variants

Made by `python tools/art/decor/lava_lamp_s6.py [install]` (from the repository root): session 5's paint with its
colours swapped.

**Images:**

| What | Renders | In game |
|---|---|---|
| Seven colourways | [colourways_three_quarter_colour.png](colourways_three_quarter_colour.png), [colourways_front_grey.png](colourways_front_grey.png) | [ingame_colourways.png](ingame_colourways.png) (day, then night) |
| Off / warming / on | [states_three_quarter_colour.png](states_three_quarter_colour.png) | [ingame_states.png](ingame_states.png) (left to right: on, warming, off; day, then night) |

- **Numbers:** [variants_report.json](variants_report.json).
- **In game:** real 26.2 client on server b, 2026-11-23.

## Colourways

Each wax is a four-band ramp from one base colour: a hot core, the base, a deeper outer band and a dark rim. The
liquid deepens 7% toward the cap, and the corner line is the liquid, paler.

| Name | Wax | Liquid | Metal | Strongest band vs room (L*) |
|---|---|---|---|---|
| **classic** | red | yellow | copper | 19 (rim) |
| **ember** | yellow | red | gold | 20 (core) |
| **midnight** | pale orange | blue | black | 17 (core) |
| **orchid** | pink | purple | chrome | 17 (core) |
| **lagoon** | lime | teal | chrome | 19 (core) |
| **frost** | white | blue | chrome | 21 (core) |
| **soul** | cyan, like soul fire | deep violet | iron | 29 (core) |

"Strongest band vs room" uses session 4's see-through check. The wax and the room behind the lamp are both seen
through the glass, against walls of value 30, 50 and 70. The number is the band's smallest gap over the three walls.

- **The value rule changed.** "The rim and outer band at least 12 from the room" only fits dark wax in light liquid,
  like the classic. Light wax in dark liquid reads by its core, and its dark rim simply melts into the liquid. The
  rule is now: **the strongest band at least 15 from the room on every wall**. All seven pass.
- **Midnight's wax went paler** (from orange to pale orange) to pass: its best band was 14.
- **Frost's wax reads light blue in game:** you see the white wax through blue liquid. It's still the palest of the
  seven.
- **Night:** every colourway glows. The metal goes dark and the glass stays lit (`brightness` on the glass bone).

## Off / warming / on (the classic)

| State | Wax | Liquid |
|---|---|---|
| **off** | one matte lump settled into the bottom of the bulge, flat dull red, not lit | pale, nearly clear |
| **warming** | session 2's "melting" frame (a dome swelling out of the pool, a blob at the top), dimly lit | slightly paler |
| **on** | session 5's paint, the wax rising | |

- **Found in game:** the off lamp's wax still glows at night (the right lamp in the night half of
  [ingame_states.png](ingame_states.png)). It sits in the same `glow_` bones as the lit wax.
  - So "off" can't just be a paint swap or an animation on the same model. It needs its own model whose wax bones
    aren't tagged `glow_`, and no glass brightness.
  - That's for session 8, when clicking the lamp switches it.
- **Warming and on** differ by the wax's shape and a dimmer core. In session 7 the warming look is the start of the
  animation: the pool melting into the first rising blob.

## On server b

Review models `lava_lamp_<colourway>`, `lava_lamp_classic_off` and `lava_lamp_classic_warming` are in BetterModel's
models folder. A test mob for each, `LAVA_LAMP_<NAME>`, is in pack `LavaLampTest`, in the files
`LavaLampVariants.yml`. They're test rigs and come out before b's pack is used for the Occultech pack.

## Open for the user

- **Which colourways ship.** All seven pass. Each one is a model, and so a pack entry and an item.
- **Delivery choice, for session 8:**
  - one model per colourway, the simple way;
  - or one model with a texture swap per colourway, if BetterModel can swap textures at runtime: fewer models, but
    a risk to check.
