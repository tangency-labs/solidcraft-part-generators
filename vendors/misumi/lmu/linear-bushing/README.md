# MISUMI LMU and LMUW standard linear bushings

Version 0.1.0: the standard single (`LMU`) and double (`LMUW`) linear bushings from MISUMI's 2019 US catalog, as used in Voron
printers. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><dr>`: the type and the shaft diameter dr in millimeters, which is the bore of the bushing. For example `LMU8` is the
8 mm single bushing (15 mm outside, 24 mm long) and `LMUW8` the 8 mm double bushing (15 mm outside, 45 mm long).

| Type | Catalog page | Shaft diameters dr | Codes | Example |
| --- | --- | --- | --- | --- |
| `LMU` single | 2019 US p.375 | 3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50 | 15 | `LMU8` |
| `LMUW` double | p.375 | the same | 15 | `LMUW8` |

Only shaft diameters the catalog prints are accepted. `codes.txt` builds a sample; `tests/test_misumi_lmu.py` reads every row.

## Voron bearing covered

The 8 mm long bearing the Voron printers call LM8LUU (8 x 15 x 45) is MISUMI's double bushing `LMUW8`. The common LM8UU
(8 x 15 x 24) is the single `LMU8`.

## What is modeled

- A plain tube along X from x = 0 to x = L with bore dr and outside diameter D.
- Printed and checked: dr, D and L.
- Appearance (never checked): the balls, the retainer, the seals and the retaining ring grooves are not drawn.
- Not modeled: the printed groove position B, width W and diameter D1, the tolerances, the load ratings and the mass.
- Not modeled either: the rounds r at both ends, printed in parentheses as 0.3 to 1.5 mm by size. The ends of the part are sharp.

## Left out

The no-seal LMU-N and LMUW-N, the flanged, black chrome, resin and stainless versions, the greased, short, compact, medium,
long and housed bushings and the ball splines. The 2019 US catalog is the newest edition MISUMI serves as a text PDF.

## Changes

- **0.1.3:** the printed masses are recorded in `data/masses.csv`, as evidence only. No part changed.
- **0.1.2:** says that the printed end rounds r are not modeled. No part changed.
- **0.1.1, changed:** codes with an L, G or H suffix (for example `LMU12L`) moved to `misumi.lb.linear-bushing`;
  the plain `LMU<d>` and `LMUW<d>` codes stay here and build unchanged.

Not made, endorsed or checked by MISUMI.
