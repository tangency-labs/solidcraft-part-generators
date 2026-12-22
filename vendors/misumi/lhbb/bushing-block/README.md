# MISUMI wide linear bushing blocks

`misumi.lhbb.bushing-block` 0.1.0: aluminum pillow blocks with two linear bushings, `LHBBW` (double), `LHBBS` (medium long) and `LHBBL` (long).
Source: MISUMI FA catalog 2019 US, p.400 (the later edition of the page file, `_001`), with the bushing sizes of p.375. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><dr>`, for example `LHBBW12`, with `L`, `G` or `H` for greased bushings (`LHBBL20H`). The letter does not change the shape.

| Type | Block | Bushings | dr |
| --- | --- | --- | --- |
| `LHBBW` | double | LMU | 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50 |
| `LHBBWF` | double | LMUF | the same |
| `SLHBBW` | double | SLMU | the same |
| `SLHBBWF` | double | SLMUS | the same |
| `LHBBS` | medium long | LMU | 16, 20, 25, 30 |
| `LHBBL` | long | LMU | 10, 12, 13, 16, 20, 25, 30 |

Refused: dr 5 (printed without a thread depth), any other dr, a dr the type does not offer, and the clamp-lever blocks `LHSSC`, `LHSLC`,
`LHSSWC` and `LHSLWC` of p.401 (no printed size for their shaft clamp collar). `codes.txt` builds every offered type and dr.

## What is modeled

The bore lies along X. The mounting face, the top of the catalog's end view, is at z = +h above the bore axis; the datum side face is at
y = -W/2 and the grease fitting on +y.

- **Printed and checked:** L, L1, h, H, H1, H2, W, W1, (A), (B), C, the mounting holes (M tapped ell deep from the mounting face, d below it to
  the face H1), N, P, and dr, D and L of the two bushings.
- **Measured from the drawing, not a printed dimension:** the width of the lower boss (0.54 W), its 45 degree sides, the 45 degree sides of the
  top recess and the step inward below H2 (drawn like C).
- **Appearance, approximate:** the bushings are plain sleeves, one flush with each end face; the grease fitting is a plain cylinder; the mounting
  threads are cosmetic, on a tap drill that the page does not print.
- **Left out:** countersinks, the chamfers of the end faces, retaining rings, balls, seals and the hole under the grease fitting.

The page's drawings are one for all sizes, so the measured proportions are those of that one drawing. The outline is not a clearance drawing.
