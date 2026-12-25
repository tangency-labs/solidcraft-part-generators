# MISUMI L wide blocks

`misumi.alb.l-wide-block` 0.1.0: L blocks whose two legs carry a row of dowel and screw holes across the width. Source: MISUMI FA catalog 2019 US, pp.1892
to 1894. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`ALB<specification>`, for example `ALB110M`; the page writes `ALB 110M`. The 26 metric blocks are made:

| Page | Holes | Series | Base holes | Upright holes | Dowel holes base, upright | A-36 steel, 304 stainless steel |
| --- | --- | --- | --- | --- | --- | --- |
| 1892 | 3 | 25 | M10 | M10 | 8F7, 8F7 | 100M, 101M |
| 1892 | 3 | 25 | M10 | 11 | 8F7, 8F7 | 102M, 103M |
| 1892 | 3 | 20 | M8 | M8 | 8F7, 8H6 | 570M, 571M |
| 1892 | 3 | 20 | M8 | 9 | 8F7, 8H6 | 572M, 573M |
| 1893 | 4, standard | 25 | 11 | M10 | 8F7, 8F7 | 115M, 116M |
| 1893 | 4, standard | 20 | 9 | M8 | 6H6, 6H6 | 415M, 416M |
| 1893 | 4, standard | 20 | 9 | M8 | 8H6, 8H6 | 531M, 532M |
| 1894 | 4, opposite | 25 | M10 | M10 | 8F7, 8F7 | 110M, 111M |
| 1894 | 4, opposite | 25 | 11 | M10 | 8F7, 8F7 | 112M, 113M |
| 1894 | 4, opposite | 20 | M8 | M8 | 6H6, 6H6 | 410M, 411M |
| 1894 | 4, opposite | 20 | 9 | M8 | 6H6, 6H6 | 412M, 413M |
| 1894 | 4, opposite | 20 | M8 | M8 | 8H6, 8H6 | 521M, 522M |
| 1894 | 4, opposite | 20 | 9 | M8 | 8H6, 8H6 | 523M, 524M |

The ten inch blocks of the same pages (the same numbers without M) are refused; the refusal names the metric block. Other ALB numbers belong to other
blocks of the catalog and are not read here.

## What is modeled

The section lies in X and Z: the upright leg on the left, the free end of the base at positive X. The hole line of the base is x = 0, that of the upright leg
z = 0. Y runs from left to right in the front view, seen from the free end of the base, and starts at the first dowel hole. The standard blocks reach 24.0 to
the left and 39.0 to the right of it, the opposite ones 9.0 and 54.0: each is the mirror image of the other.

- **Printed and checked:** both legs, the width and the chamfer; the place of every hole; the diameter of the through holes; the thread size.
- **Drawn at the middle of the limits:** the dowel holes, 8.0205 (8F7), 8.0045 (8H6) and 6.004 mm (6H6).
- **Approximate:** the threads are cosmetic, on an estimated tap drill of 8.5 mm (M10) or 6.8 mm (M8).
- **Left out:** the radius of the inner corner, printed as R 0.50 max.; edge breaks and hole chamfers, which carry no size.
- **Not checked:** general tolerances, surface roughness, material and coating.
