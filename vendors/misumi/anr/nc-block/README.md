# MISUMI rectangular NC blocks

`misumi.anr.nc-block` 0.1.0: the wide blocks with a row of dowel and screw holes near one edge, through the thickness or into the narrow side. Source: MISUMI FA
catalog 2019 US, pp.1927 to 1930. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`ANR-<specification number>`, for example `ANR-140`. All 60 printed numbers are made. Each stands for one block, A x 100 x 25 or 20 mm, in one material:

| Page | Holes | Series | Dowel holes | A 80 | A 120 |
| --- | --- | --- | --- | --- | --- |
| 1927 | 3 through | 25 | 8F7 | M10: 130, 131; 11: 132, 133 | M10: 134, 135; 11: 136, 137 |
| 1927 | 3 through | 20 | 8F7 | M8: 600, 601; 9: 602, 603 | M8: 604, 605; 9: 606, 607 |
| 1928 | 3 side holes | 25 | 8F7 | M10: 230, 231 | M10: 232, 233 |
| 1928 | 3 side holes | 20 | 8F7 | M8: 320, 321 | M8: 322, 323 |
| 1929 | 4 through | 25 | 8F7 | M10: 140, 141; 11: 142, 143 | M10: 144, 145; 11: 146, 147 |
| 1929 | 4 through | 20 | 6F7 | M8: 440, 441; 9: 442, 443 | M8: 444, 445; 9: 446, 447 |
| 1929 | 4 through | 20 | 8F7 | M8: 301, 302; 9: 303, 304 | M8: 305, 306; 9: 307, 308 |
| 1930 | 4 side holes | 25 | 8F7 | M10: 240, 241 | M10: 242, 243 |
| 1930 | 4 side holes | 20 | 6F7 | M8: 540, 541 | M8: 542, 543 |
| 1930 | 4 side holes | 20 | 8F7 | M8: 311, 312 | M8: 313, 314 |

The first number of a pair is 4140 alloy steel with black oxide, the second 304 stainless steel. Any other number is refused.

## What is modeled

The block stands as in the front view: X to the right from the hole line, Z up from the first dowel hole, Y from the drilled face to the back.

- **Printed and checked:** A, the 100 mm side and the thickness; the place of every hole, counted from the first dowel hole, 9.0 above the bottom edge; the
  distance of the hole line from the right edge; the diameter of the through holes; the thread size; the depth of the side holes.
- **Drawn at the middle of the limits:** the dowel holes, 8.0205 mm (8F7) and 6.016 mm (6F7).
- **Approximate:** the threads are cosmetic, on an estimated tap drill of 8.5 mm (M10) or 6.8 mm (M8).
- **Left out:** the drill points and the longer tap drill of the side holes, the part number marking, edge breaks and hole chamfers; none has a printed size.
- **Not checked:** general tolerances, surface roughness, material and coating.
