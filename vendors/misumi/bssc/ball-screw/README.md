# MISUMI compact-nut rolled ball screws (BSSC, BSSCK)

`misumi.bssc.ball-screw` 0.1.0: rolled ball screws with a compact flanged nut, shaft 8 lead 2 and shaft 10 lead 4, both ends machined for
support units. Source: MISUMI FA catalog 2019 US, pp.770 and 771. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | F, length of the last journal | P, its diameter | L, whole mm |
| --- | --- | --- | --- |
| `BSSC0802-<L>` | 7.5 | 4.5 | 100 to 400 |
| `BSSC1004-<L>` | 10 | 6 | 150 to 600 |
| `BSSCK0802-<L>-F<F>-P<P>` | 8 to 12 with P 4, 8 to 13 with P 4.5 | 4 or 4.5 | 100 to 400 |

Examples: `BSSC1004-200`, `BSSCK0802-200-F10-P4.5`. **L is the overall length, both machined ends included.**

`BSSCK1004` is refused: the page prints F 150 to 600 mm for it, which repeats its L range, and also F at most 3 x P, 18 mm. No F meets both.
The refusal names the `BSSC1004` code of the same length. Also refused, with the reason: other sizes, L or F outside the range or not in whole
millimeters, F and P on a `BSSC` code, and the alterations of p.771 (NC, RLC, RNC, FC, SZC, KC, KLC, SC, SWC, SGC, TAS).

## What is modeled

Three bodies. The screw lies along X with the support side end at x = 0 and the fixed side end at x = L. The oil inlet points to +Z.

| From x = 0 to x = L | 0802 | 1004 |
| --- | --- | --- |
| Support side journal, with a ring groove whose far wall is 6.8 from the shoulder | 6 x 9 | 6 x 9 |
| Ball thread, its left shoulder chamfered | 8 x (L - 38.5 - F) | 10 x (L - 44 - F) |
| Collar on the bearing seat, against the right shoulder | 9.5 x 7 | 10 x 8 |
| Rest of the bearing seat, ending in the fine thread | M6x0.75, 7 long | M8x1, 9 long |
| Last journal | P x F | P x F |

The nut's flange is on the fixed side of its barrel, with two flats. Four holes sit 30 degrees from the oil inlet's axis; on 1004 they are
counterbored in the face away from the barrel.

- **Printed and checked:** every length and diameter above, the ring groove, the chamfers, the nut, its holes, counterbores and oil inlet
  thread, the collar, and the side each of them is on.
- **Chosen:** the nut stands in the middle of its motion range Y.
- **Measured from the drawing, not a printed dimension:** the oil inlet sits 3 mm (0802) or 5.5 mm (1004) from the barrel side of the flange.
- **Appearance, approximate:** the ball thread is a plain cylinder at the outer diameter, and the nut's bore has the same diameter. The page
  gives the root diameter in parentheses, 7 and 8.4 mm. The oil inlet's tap drill ends at the thread depth.
- **Left out:** ball groove, balls, return path, corner radii (R0.2 or less), the neck between barrel and flange, the seal recess.
- **Nominal:** printed limits are not modeled. The journals, the bearing seats and the nut barrel are drawn 0.002 to 0.007 mm larger than
  their largest printed size.

The full list is `not_guaranteed` in `generator.toml`.

## Fitting parts

The page recommends the support units BSV and BRW No. 6 or 8S (fixed side), BUV and BUR No. 6 or 8 (support side) and the nut brackets BNFB,
BNFM, BNFR and BNFA No. 802C or 1004C.
