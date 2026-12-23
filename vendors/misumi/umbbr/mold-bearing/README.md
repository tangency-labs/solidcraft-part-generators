# MISUMI crowned mold bearings

`misumi.umbbr.mold-bearing` 0.1.0: ball bearings with a crowned urethane or silicone rubber tire molded on the outer ring (UMBBR, UMBWR, UMSBR,
UMSWR and SUMBBR). Source: MISUMI FA catalog 2019 US, p.1170 (types, drawings, sizes) and p.1171 (part number example, available types).
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>-<D>`, for example `UMBBR25-65`: 64 codes, all of them in `codes.txt`.

| Type | Bearing | Tire | Sizes d-D |
| --- | --- | --- | --- |
| `UMBBR` | 52100 bearing steel | urethane, Shore A90, black | all 16 |
| `UMBWR` | 52100 bearing steel | urethane, Shore A90, white | all 16 |
| `SUMBBR` | 52100 bearing steel | silicone rubber, Shore A70, light gray | all 16 |
| `UMSBR` | 440C stainless steel | urethane, Shore A90, black | 4-13 to 8-30 |
| `UMSWR` | 440C stainless steel | urethane, Shore A90, white | 4-13 to 8-30 |

- Shape A, the bearing as wide as the tire: 3-12, 4-13, 4-16, 5-16, 5-20, 6-20, 6-28, 8-28.
- Shape B, the bearing narrower than the tire: 8-30, 10-30, 10-40, 15-40, 15-45, 20-45, 20-55, 25-65.

Any other size is refused with the printed list. A stainless steel type in 3-12 or from 10-30 up is refused with the steel bearing code for that
size. `UMBBR2565` and `UMBBR25X65` are answered with `UMBBR25-65`. SolidCraft and the checker give the same words.

## What is modeled

Two bodies along the X axis, the tire and the bearing, with one side face of the tire at x = 0 and the other at x = B.

- **Printed and checked:** D over the crown, the crown radius R on both sides, the width B; d, the bearing's outside D1 and the tire's bore
  around it, the bearing's width (B1 in shape B, B in shape A) and its place in the middle of the tire; the rounds r at both ends of the bore,
  drawn at their printed minimum.
- **Scaled from the drawing, never checked:** in shape B the tire reaches a little below D1 on both sides of the bearing. The page draws this lip
  without a size (`data/lip.csv`, 0.7 to 2.2 mm).
- **Left out:** the balls, the cage, the shields and the ring lands, the edges of the outer ring, and the rounder tire corners of the two section
  drawings. None of them has a size on the page.

The plain ball bearings are `misumi.brg.ball-bearing`.
