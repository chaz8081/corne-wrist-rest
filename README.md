# Corne wrist rest with stackable tenting

A 3D-printable wrist rest for a 5-column (3x5+3) Corne. Solid wedges set the
tent angle, so there are no hinges or legs to loosen or fold.

![Tent options: 0, 5, 10 and 15 degrees](docs/options.png)

| Stack, bottom to top | Tent | Highest point |
|:--|--:|--:|
| base + pad | 0° | 18 mm |
| base + 5° + pad | 5° | 27 mm |
| base + 10° + pad | 10° | 35 mm |
| base + 5° + 10° + pad | 15° | 44 mm |
| base + 10° + 10° + pad | 20° | 50 mm |

The 20° stack needs one extra 10° wedge per hand. Heights exclude rubber feet.

## Print

For both hands, print two of each file in `stl/`. Editable CAD files are in `step/`.

| Part | Quantity | Size (mm) | Filament each | Time each |
|:--|--:|:--|--:|--:|
| `pad.stl` | 2 | 90 x 75 x 14 | 39 g | 1 h 38 min |
| `base.stl` | 2 | 114 x 99 x 8 | 32 g | 1 h 00 min |
| `wedge_5deg.stl` | 2 | 90 x 75 x 12 | 28 g | 1 h 11 min |
| `wedge_10deg.stl` | 2 | 90 x 75 x 19 | 37 g | 1 h 35 min |

Estimates come from Bambu Studio: H2C, 0.4 mm nozzle, PETG HF, one part per plate.

- Print in the orientation supplied. No supports.
- 0.20 mm layers, 4 walls, 25% gyroid infill.
- PETG or PLA both work.
- Print one base and one pad first. If the pegs are tight, raise `peg_clear`.

## Assemble

![Exploded view](docs/exploded.png)

1. Stick four 10 mm rubber feet into the recesses under each base. They provide
   the grip, so do not skip them.
2. Put the pegs on the thumb side. That is the high side.
3. Stack the wedges with their pegs on the same side, then add the pad. The
   thicker end of the pad faces the keyboard.
4. For the other hand, turn the base and wedges 180°. The parts are the same.
5. Place the base close to the front of the case, under the four outer columns.

**Optional magnets (6 x 2 mm):** they hold the stack together when you lift it.
A full 15° stack takes 12 per hand. Glue one into each peg. For the sockets,
push out the single thin layer in the socket roof, then glue a magnet into the
hole behind it. Check polarity before gluing. Keep the same pole facing up
everywhere. Without magnets, lift the rest by its base.

## Adjust

Edit `Params` in `src/wrist_rest.py`. The most useful values:

- `pad_h`: pad height. Lower it for low-profile switches.
- `width`, `depth`: palm area.
- `WEDGES`: available angles, for example `(5, 10, 7.5)`.

Then rebuild and check:

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
```

```bash
.venv/bin/python src/export.py && .venv/bin/python -m pytest -n auto tests
```

`.venv/bin/python src/render.py` refreshes the pictures.

## What is checked

The tests cover watertight meshes, overhangs, part collisions, seating, tent
angle, tipping and clearance to the case. In the tipping test, a straight-down
push anywhere on the pad must land inside the rubber feet, up to 20°. Case
clearance uses the outline of the official
[3x5 case](https://github.com/foostan/crkbd/tree/main/cases/3x5), lying flat.

The design has not been test-printed.
