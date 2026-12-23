# MISUMI sheet metal brackets for the HFS8-45 series

`misumi.hptts8.sheet-bracket` 0.1.0: flat and bent plate brackets that join 45 mm aluminum extrusions (HFS8-45 series, slot 10). Source: MISUMI FA
catalog 2019 US, p.2830. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

The printed part number. `-SET` orders the screws and nuts with it: `HPTTS8-SET` (the page says the order is then not RoHS compliant).

| Part number | Shape | Outline | T | Openings |
| --- | --- | --- | --- | --- |
| `HPTTS8`, `SHPTTS8` | T plate | 100 x 90, 28 wide | 3.2 / 3 | 4 holes |
| `HPTTD8-45` | wide T plate | 225 x 180, 88 wide | 3.2 | 8 holes |
| `HPTPS8` | cross plate | 100 x 150, 28 wide | 3.2 | 6 holes |
| `HPTBS8`, `SHPTBS8` | bent angle | 40 x 40, 35 wide | 4.5 / 4 | 1 hole, 1 slot |
| `SHPTBD8-45` | bent angle | 45 x 45, 85 wide | 4 | 2 holes, 2 slots |
| `HPTGS8` | diagonal brace | 275 x 275, 38 wide | 4.5 | 4 holes |

All holes are 9 mm, all slots 9 mm wide, for M8 screws. An `S` in front is 304 stainless steel.

## Not listed

`SHPTTD8-45`, `SHPTPS8` and `SHPTGS8` have no stainless steel form on the page, and `HPTBD8-45` has no steel form; the refusal names the listed part.

## How the parts lie

- Flat plates lie as printed, back at z = 0, the lower end at y = 0, the middle at x = 0. The bar of a T plate is at the top.
- Bent angles: the foot runs along +Y and has the round holes, the upright runs along +Z and has the slots. Their outside faces are z = 0 and y = 0.
- `HPTGS8`: the foot tab starts at y = 0 on z = 0, the top tab ends at z = 275 with its outside face at y = 275.

## What is modeled

- **Printed and checked:** outline, T, corner rounds and chamfers, every hole and slot with its place, and the bend points of the brace.
- **Scaled from the drawing, approximate:** the bend radii of the angles, 2.4 mm outside and 1.2 mm inside.
- **Drawn in the middle without a number, not checked:** the stem of `HPTTD8-45`, the arms of `HPTPS8` and its holes across the bar and the upright arm, the upright
  slots of the angles across the width, and the foot holes of `SHPTBD8-45` across the width.
- **In no view, not checked:** the foot tab holes of `HPTGS8` across the width; 19 is drawn for the top tab only.
- **Where the page differs from itself:** `4-R2` counts two round corners on each leg, while the small end view of `HPTBS8` draws the upright's
  corners square. The part follows the printed count.
- **Not checked:** mass, material and surface treatment.
- **Not modeled:** the screws and nuts of `-SET`.
