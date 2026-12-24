# MISUMI L-shaped NC blocks

`misumi.anl.nc-block` 0.1.0: L blocks whose short leg carries a row of dowel and screw holes. Source: MISUMI FA catalog 2019 US, pp.1924 to 1926. Every
data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`ANL-<specification number>`, for example `ANL-104`. 24 of the 40 printed numbers are made:

| Page | Holes | W | B | Dowel holes | Selection holes | A 60 | A 100 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1924 | 3 through | 25 | 69 | 8F7 | M10 | 060, 061 | 100, 101 |
| 1924 | 3 through | 25 | 69 | 8F7 | 11 | 062, 063 | 102, 103 |
| 1925 | 4 through | 25 | 84 | 8F7 | 9 | 066, 067 | 106, 107 |
| 1926 | 4, one under the upright leg | 25 | 69 | 8F7 | M10 | 064, 065 | 104, 105 |
| 1926 | 4, one under the upright leg | 20 | 64 | 8F7 | M8 | 211, 212 | 311, 312 |
| 1926 | 4, one under the upright leg | 20 | 64 | 6F7 | M8 | 364, 365 | 404, 405 |

The first number of a pair is 4140 alloy steel with black oxide, the second 304 stainless steel.

Two printed groups are refused with the reason, because the page leaves a size of the solid open:

- 215 to 218 and 225 to 228 (p.1924, 20 series): the upright leg starts at 25.0 and covers the dowel hole at 30.000, whose depth is not printed.
- 221, 222, 366, 367, 406, 407, 411, 412 (p.1925, 20 series): the height of the short leg is not printed.

## What is modeled

X runs from the first dowel hole toward the upright leg, Z up from the bottom, Y across the block from the hole line.

- **Printed and checked:** A, B, W, the height of the short leg and both faces of the upright leg; the place of every hole from the first dowel hole; the
  diameter of the through holes; the thread size; the thread depth under the upright leg.
- **Drawn at the middle of the limits:** the dowel holes, 8.0205 mm (8F7) and 6.016 mm (6F7).
- **Approximate:** the threads are cosmetic, on an estimated tap drill of 8.5 mm (M10) or 6.8 mm (M8).
- **Left out:** the drill point and the longer tap drill under the upright leg, the part number marking, edge breaks and hole chamfers; none has a printed
  size. The inner corner is sharp.
- **As printed:** the 25 series block of p.1925 has diameter 9 through holes. The last hole of p.1926 lies 15.00 beyond the 30.000 hole.
- **Not checked:** general tolerances, surface roughness, material and coating.
