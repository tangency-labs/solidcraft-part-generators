# MISUMI base plates for leveling mounts and casters

`misumi.hajp.base-plate` 0.1.0: the steel plates that carry a leveling mount, a caster or both under an aluminum extrusion frame. Source: MISUMI FA
catalog 2019 US, p.2921 (drawings, sizes, materials) and p.2920 (the units the plates belong to). Every data row in `data/` cites its page. Not made,
endorsed or checked by MISUMI.

## Codes

`<type><No.>`, for example `HAJP5` or `HAJPCS6060`. All 30 printed codes are made.

| Types | Material | No. |
| --- | --- | --- |
| `HAJP`, `HAJPSS` | carbon steel with trivalent chromate, 304 stainless steel | 5, 6, 8 |
| `HAJPC`, `HAJPCS` | the same | 5, 6, 8, 2525, 54040, 5050, 6060, 8080, 9090 |
| `HAJPD`, `HAJPDS` | the same | 5, 6, 8 |

The page prints `8*`: the asterisk is a note (No. 8 fits the 8-45 extrusions too), so the code is `HAJP8`. A note on the page writes 5040 for the
plate that its table calls 54040; `HAJPC5040` is answered with `HAJPC54040`. A No. that the page does not list for a type is refused with the list
and, where there is one, the code that has it. The complete units with a leveling mount (`HAJPS`, `HAJPSSS`, p.2920) are not made; the refusal names their plate.

## What is modeled

The plate as drawn: the lower left corner at the origin, x to the right, y up, the drawn face at z = T. HAJPD has its left tip at x = 0. The page has seven
hole layouts, and L1 to L9 mean something else in each; every layout is a design of its own.

- **Printed and checked:** the outline and thickness; the place, size and depth of every hole, each measured from the edge its dimension line starts at; thread
  size and place; the counterbores of No. 6060, on the drawn face.
- **Follows from printed lengths (HAJPD):** the angle of the slanted ends (from A, B, L1, L2 and L6) and the distance of the four plain holes from the slanted edge
  (from L3 + L4 + L3: 8.7, 13.8 and 19.7 mm for No. 5, 6 and 8). The page prints neither, and a real plate may differ by about 1.5 mm. **Measure the plate before
  you make a part that depends on that distance.**
- **Approximate:** the threads are cosmetic; the coarse pitch and the tap drill are not on the page.
- **Not checked:** mass, material and surface treatment. The printed mass does not fit the printed size for HAJPC8, HAJPC5050, HAJPD5 and HAJPD8.
  For HAJPD5 and HAJPD8 it would fit 9 mm and 16 mm of thickness instead of the printed 6 and 12; measure the plate if the thickness matters.
