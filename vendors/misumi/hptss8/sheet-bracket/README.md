# MISUMI sheet metal plates and brackets for the HFS8 series

`misumi.hptss8.sheet-bracket` 0.1.0: flat and bent plates that join 40 mm and 45 mm aluminum extrusions (HFS8 and HFS8-45 series, slot 10).
Source: MISUMI FA catalog 2019 US, pp.2794, 2795, 2828 and 2829. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

The printed part number; an `S` in front is 304 stainless steel. `-SET` orders the screws and nuts with it: `HPTSS8-SET`.

| Part number | Shape | Outline | T steel / stainless | Openings |
| --- | --- | --- | --- | --- |
| `HPTSS8`, `SHPTSS8` | strip | 75 x 35 | 3.2 / 3 | 2 holes |
| `HPTSSL8`, `SHPTSSL8` | strip | 155 x 35 | 3.2 / 3 | 4 holes |
| `HPTSS8-45`, `SHPTSS8-45` | strip | 80 x 40 | 3.2 / 3 | 2 holes, pitch 45 |
| `HPTSSL8-45`, `SHPTSSL8-45` | strip | 170 x 40 | 3.2 / 3 | 4 holes, pitch 45 |
| `HPTLS8`, `SHPTLS8` | L plate | 85 x 85, 28 wide | 3.2 / 3 | 4 holes |
| `HPTLD8` | wide L plate | 160 x 160, 78 wide | 3.2 | 8 holes |
| `HPTLD8-45` | wide L plate | 180 x 180, 88 wide | 3.2 | 8 holes, pitch 45 |
| `HPTLD8-50` | wide L plate | 200 x 200, 98 wide | 3.2 | 8 holes, pitch 50 |
| `HPTCUL8`, `SHPTCUL8` | gusset plate | 150 x 150 | 3.2 / 3 | 4 holes |
| `HPTBD8` | bent angle | 40 x 40, 75 wide | 4.5 | 2 holes, 2 slots |
| `HPTBDW8` | bent angle | 80 x 80, 75 wide | 6 | 8 slots |

All holes are 9 mm and all slots 9 mm wide, for M8 screws.

## Not made

The page does not print every size of these parts, and a hole pitch or an outline is not guessed:

| Part number | Missing size |
| --- | --- |
| `HPTSD8`, `SHPTSD8`, `HPTSD8-45`, `SHPTSD8-45`, `HPTSD8-50` | the hole pitch across the plate (it is printed for the other direction only) |
| `HPTLN8`, `SHPTLN8` | the places of the holes in the foot |
| `HPTUL8`, `HPTWUL8`, `HPTUL8-45`, `HPTWUL8-45` | the end widths beside the slanted edge |

`SHPTLD8`, `SHPTLD8-45`, `SHPTLD8-50`, `SHPTUL8`, `SHPTWUL8` and `SHPTBDW8` are not in the catalog and are refused too.

p.2795 also prints parts that `misumi.hptts8.sheet-bracket` reads. It makes `HPTTS8`, `HPTPS8`, `HPTBS8` and `HPTGS8`; for `HPTTD8` and `SHPTBD8` it
points to its `-45` parts, which are other plates, so these two are not available yet.

## How the parts lie

- Flat plates lie as printed, back at z = 0. The heel of an L plate is at the origin, the square corner of the gusset at the top left.
- Bent angles: the foot runs along +Y and has the round holes of `HPTBD8`, the upright runs along +Z and has the slots. Their outside faces are z = 0
  and y = 0. `HPTBDW8` has slots in both legs.

## What is modeled

- **Printed and checked:** outline, T, corner rounds and chamfers, every hole and slot with its place.
- **Scaled from the drawing, approximate:** the bend radii, 2.4 mm outside and 1.2 mm inside.
- **Drawn in the middle without a number, not checked:** the hole row across the strips, the foot holes of `HPTBD8` and the upright slots across the
  width.
- **Not checked:** mass, material and surface treatment. The page prints one mass for steel and stainless steel.
- **Not modeled:** the screws and nuts of `-SET`.
