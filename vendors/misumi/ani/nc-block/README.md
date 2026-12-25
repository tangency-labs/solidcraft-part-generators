# MISUMI I-shaped NC blocks

`misumi.ani.nc-block` 0.1.0: the straight blocks with a row of dowel and screw holes that carry locators on a tooling fixture. Source: MISUMI FA
catalog 2019 US, p.1922 (three holes) and p.1923 (four holes). Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`ANI-<specification number>`, for example `ANI-084`. All 40 printed numbers are made. Each number stands for one block in one material:

| Holes | Section | Dowel holes | Selection hole | A | 4140 alloy steel M, N | 304 stainless steel M, N |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 25 x 25 | 8F7 | M10 or 11 | 80 | 080, 082 | 081, 083 |
| 3 | 25 x 25 | 8F7 | M10 or 11 | 120 | 120, 122 | 121, 123 |
| 3 | 20 x 20 | 8F7 | M8 or 9 | 80 | 206, 208 | 207, 209 |
| 3 | 20 x 20 | 8F7 | M8 or 9 | 120 | 216, 218 | 217, 219 |
| 4 | 25 x 25 | 8F7 | M10 or 11 | 80 | 084, 086 | 085, 087 |
| 4 | 25 x 25 | 8F7 | M10 or 11 | 120 | 126, 128 | 127, 129 |
| 4 | 20 x 20 | 8F7 | M8 or 9 | 80 | 201, 203 | 202, 204 |
| 4 | 20 x 20 | 6F7 | M8 or 9 | 80 | 384, 386 | 385, 387 |
| 4 | 20 x 20 | 8F7 | M8 or 9 | 120 | 211, 213 | 212, 214 |
| 4 | 20 x 20 | 6F7 | M8 or 9 | 120 | 426, 428 | 427, 429 |

Any other number is refused; a number that only lacks its leading zero is answered with the printed one.

## What is modeled

The block stands as in the front view: X to the right from the hole line, Z up from the first dowel hole, Y from the front face to the back.

- **Printed and checked:** A, B and the width; the place of every hole, counted from the first dowel hole, 9.0 above the bottom edge; the diameter of the
  through holes; the thread size; that every hole is open at both ends.
- **Drawn at the middle of the limits:** the dowel holes, 8.0205 mm (8F7) and 6.016 mm (6F7).
- **Approximate:** the threads are cosmetic, on an estimated tap drill of 8.5 mm (M10) or 6.8 mm (M8).
- **Left out:** the part number marking, edge breaks and hole chamfers, which carry no size on the page.
- **Not checked:** general tolerances, surface roughness, material and coating.
