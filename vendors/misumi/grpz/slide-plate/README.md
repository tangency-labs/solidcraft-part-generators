# MISUMI configurable oil free slide plates

`misumi.grpz.slide-plate` 0.1.0: copper alloy slide plates with embedded solid lubricant, in a length and width of your choice (GRPZ). Source: MISUMI
FA catalog 2019 US, p.734. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`GRPZ<holes>-<A>-<B>-<T>-<screw>`, for example `GRPZ4H-150-100-10-Z6`: 4 holes, A 150 long, B 100 wide, T 10 thick, counterbored for M6.

| Type | Holes | A | B | Screw, T 5 | Screw, T 10 |
| --- | --- | --- | --- | --- | --- |
| `GRPZ2H` | 2 in one row | 50 to 150 | 28 to 80 | P5 | P6, Z6 |
| `GRPZ3H` | 3 in one row | 151 to 200 | 28 to 80 | P6 | P6, Z8 |
| `GRPZ2HA` | lower left and upper right | 50 to 150 | 50 to 80 | P5 | P6, Z6 |
| `GRPZ2HB` | upper left and lower right | 50 to 150 | 50 to 80 | P5 | P6, Z6 |
| `GRPZ4H` | 4 in two rows | 80 to 150 | 50 to 100 | P5 | P6, Z6 |
| `GRPZ6H` | 6 in two rows | 150 to 200 | 100 to 120 | P6 | P6, Z8 |

A and B are ordered in 1 mm steps, and A may not be below B. P is a countersunk hole, Z a counterbored one. The distances between the holes follow
from A and B.

The page also lists 2HA and 2HB up to B 100 and 6H up to B 150, but prints the row distance for those widths with a condition that contradicts
itself. They are refused with that reason. All refusals read the same from SolidCraft and the checker, and a code that lacks one hyphen is answered
with the code it stands for.

## What is modeled

A plate as the front view shows it: A along X, B along Y, the screw heads in the top face.

- **Printed and checked:** A, B, T, X, Y or B/2, d, d1, h, the number and corners of the holes, the four corners C1.
- **Drawn without a number:** the columns are centered in A, two rows in B.
- **Left out:** the edges C1 and C0.5 around the two faces, because the page does not say clearly which face has which; the lubricant plugs; the
  included screws.
- **Not checked:** tolerances, surface roughness and material.
