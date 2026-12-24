# MISUMI brackets for 6 series extrusions

`misumi.hblss6.bracket` 0.1.0: brackets for HFS6 frames (30 mm series, slot 8). Source: MISUMI FA catalog 2019 US, pp.2742, 2743, 2746
and 2747. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Foot x upright x width x thickness | Holes, dia 7 | Alterations |
| --- | --- | --- | --- |
| `HBLSS6`, `HBLSSB6` (black) | 30 x 30 x 20 x 5 | 1 in each leg | sets; black: SET, SEU, SEP |
| `HBLSD6`, `HBLSDB6` (black) | 30 x 30 x 50 x 5 | 2 in each leg, 30 apart | sets, and P on `HBLSD6`; black: SET, SEU, SEP |
| `HBLSD6-50` | 30 x 30 x 40 x 5 | 2 in each leg, 20 apart | sets |
| `HBLST6` | 30 x 30 x 80 x 5 | 3 in each leg | sets |
| `HBLTH6` | 51 x 51 x 22 x 9 | 1 in each leg, off the middle | C |
| `HBLTF6` | 55 x 85 x 20 x 9 | 1 in the foot, 2 in the upright | C, sets, SEC |
| `HBLTSW6` | 85 x 85 x 20 x 9 | 2 in each leg, in line | none |
| `HBLDSW6`, `HBLDSWT6` (tabs) | 60 x 60 x 26 x 5, closed triangle | 2 for M6 in each leg | none |
| `NBLTT6`, `HBLTT6` | 51 x 51 x 80 x 9 | 3 in each leg | `HBLTT6`: C, sets, SEC |
| `HBLUT6` | 80 x 80 x 80 x 14 | 3 in each leg | sets, SEC |
| `HBLUF6` | 80 x 80 x 100 x 14 | 4 in each leg | C, sets, SEC |
| `HBLTTW6` | 85 x 85 x 80 x 9 | 2 rows of 3 in each leg | C, sets, SEC |
| `HBLTFW6` | 85 x 85 x 100 x 9 | 2 rows of 4 in each leg | C, sets, SEC |

"Sets" are SET, SST, SEU, SSU, SEP and SSP: the bracket with its screws and nuts, stated in the text only. One alteration per code, for example
`HBLTT6-C`. A code that lacks its hyphen is refused with the code it stands for.

`HBLSP6`, the stainless steel bracket with slot tabs, is not made: the page prints the tab height (0.9 mm) only, not their width, length or
position, and a bracket without them would not be that part.

## Which way round

Stand at the inside of the corner with the foot pointing toward you. On the thin aluminum brackets the foot holes are 20 mm from the corner, the
upright holes 15 mm. On `HBLTH6` the holes are 10 mm from your right side face and 12 mm from the left; on `HBLSD6-P` the right hole is 10 mm from
your right side face and the left hole 20 mm from the left. Both have equal legs, so the other leg can be the foot; the offset is then on the
other side. There is no left or right version.

## What is modeled

Printed and checked: leg lengths, width, foot thickness, hole places and printed diameters, the screw boss hole, the 15 mm cover taps of p.2746,
and the counterbore floor and tabs of `HBLDSWT6`. Not printed, scaled from the figures and marked approximate: the screw boss,
cavity, diagonal walls and slots, and the hole and counterbore diameters of the triangle brackets.
The cover taps of `HBLTH6` and `HBLTF6` have no printed depth and are stated in the text only.
