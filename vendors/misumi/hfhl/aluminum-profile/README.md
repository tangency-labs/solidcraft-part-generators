# MISUMI aluminum angles, channels, flat bars and rectangular tubes

`misumi.hfhl.aluminum-profile` 0.1.0: plain aluminum profiles cut to length, with through holes where you ask for them. Source: MISUMI FA catalog 2019 US,
pp.2884 and 2885. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`{type}{size}-{T}-{L}`, with holes `{type}{size}-{T}-{L}-N{N}-{holes}`, for example `HFHL2040-2-90-N8-XA42-XB62-YA20-YB42`.

| Type | Shape | Sizes (T) | Planes with holes |
| --- | --- | --- | --- |
| `HFHL` | angle | 1530 (2), 2020 and 2040 (2, 3), 2525 and 2550 (3), 3030 and 4040 (2, 3, 5), 5050 (3), 6060 (5), 7575, 100100 and 150150 (6) | X, Y |
| `HFHC` | channel | 1515, 1530, 2020, 2040 and 2525 (2), 2550 (3) | X, Y, Z |
| `HFHF` | flat bar | 10 (3), 15 (2, 3), 20, 25 and 30 (2, 3, 5), 40 and 50 (3, 5) | Y |
| `HFHQ` | rectangular tube | 1515 and 1530 (1.5), 2020, 2040, 2525, 2550, 3030, 3060, 4040, 4080 and 5050 (2) | X, Y, Z, Q |

- Size is A and B in millimeters, A across the foot and B up the web; a flat bar has A only. L is 50 to 2000 mm in 1 mm steps.
- N is the screw size: N3, N4, N5, N6, N8 give holes of 3.5, 4.5, 5.5, 6.5 and 9 mm, one size for the whole part.
- A hole is a plane, a letter and a distance from the first end: `XA42` is the first hole in plane X, 42 mm from the end. Up to five per plane, A to E,
  the planes in the order X, Y, Z, Q. Every hole sits in the middle of its side, at least 5 + N/2 from both ends.
- Narrow sides take N3, N4 and N5 only: `HFHL1530`, `HFHC1515`, `HFHC1530`, `HFHF10`, `HFHQ1515` and `HFHQ1530`. For `HFHC1530` and `HFHQ1530` this is the strict reading: the page speaks of A and B of 15.

## How the part lies

The bar runs along +X from the first end at x = 0. Plane X is the underside, z = 0. Plane Y is the back of the web, y = 0; the foot of an angle and the legs of
a channel point to -Y. Plane Z is the top, z = B, and plane Q of a tube the far side, y = -A. A flat bar stands on edge, its width up.

## What is modeled

- **Printed and checked:** A, B, T, L, the R0.3 rounds on every corner of the section, and the diameter, wall and place of every hole.
- **Not checked:** mass, material and surface treatment.
- **Not decided by the page:** how close two holes may be. Holes that would run into each other are refused.
- **Limit of the reader:** a code has at most 110 characters after the type, so a tube with holes in nearly every place of all four planes does not fit.
