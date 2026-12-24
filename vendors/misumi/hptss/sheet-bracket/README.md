# MISUMI sheet metal brackets for the HFS5 series

`misumi.hptss.sheet-bracket` 0.1.0: flat and bent plate brackets that join 20 mm aluminum extrusions (HFS5 series, slot 6). Source: MISUMI FA
catalog 2019 US, pp.2706, 2707 and 2708. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

The printed part number; an `S` in front is 304 stainless steel. `-SET` orders the screws and nuts with it: `HPTSS5-SET`.

| Part number | Shape | Outline | T steel / stainless | Openings |
| --- | --- | --- | --- | --- |
| `HPTSS5`, `SHPTSS5` | strip | 36 x 18 | 2.3 / 2 | 2 holes |
| `HPTSSL5`, `SHPTSSL5` | strip | 80 x 18 | 2.3 / 2 | 4 holes |
| `HPTLS5`, `SHPTLS5` | L plate | 85 x 85, 18 wide | 3.2 / 2 | 4 holes |
| `HPTLD5` | wide L plate | 80 x 80, 38 wide | 2.3 | 8 holes |
| `HPTCUL5`, `SHPTCUL5` | gusset plate | 100 x 100 | 2.3 / 2 | 4 holes |
| `HPTTS5`, `SHPTTS5` | T plate | 100 x 90, 18 wide | 3.2 / 2 | 4 holes |
| `HPTTD5` | wide T plate | 110 x 80, 38 wide | 2.3 | 8 holes |
| `HPTBS5`, `SHPTBS5` | bent angle | 20 x 20, 18 wide | 2.3 / 2 | 1 hole, 1 slot |
| `HPTBD5`, `SHPTBD5` | bent angle | 20 x 20, 36 wide | 2.3 / 2 | 2 holes, 2 slots |
| `HPTBDW5`, `SHPTBDW5` | bent angle | 40 x 40, 38 wide | 3.2 / 3 | 8 slots |
| `HPTGS5` | diagonal brace | 135 x 135, 18 wide | 2.3 | 4 holes |

All holes are 5.5 mm, all slots 5.5 mm wide, for M5 screws.

## Not made

The page does not print every size of these parts, and a hole pitch or an outline is not guessed:

| Part number | Missing size |
| --- | --- |
| `HPTSD5`, `SHPTSD5` | the hole pitch across the plate (20 is printed for the other direction only) |
| `HPTLN5`, `SHPTLN5` | the place of the third hole along the foot |
| `HPTUL5`, `SHPTUL5` | the end widths beside the slanted edge, and the height of the flange on it |
| `HPTWUL5`, `SHPTWUL5` | the end widths beside the slanted edge |

`SHPTLD5`, `SHPTTD5` and `SHPTGS5` are not in the catalog; the refusal names the steel part.

## How the parts lie

- Flat plates lie as printed, back at z = 0. The heel of an L plate is at the origin, the square corner of the gusset at the top left, and the bar of a
  T plate at the top.
- Bent angles: the foot runs along +Y and has the round holes (`HPTBS5`, `HPTBD5`), the upright runs along +Z and has the slots. Their outside faces
  are z = 0 and y = 0.
- `HPTGS5`: the foot tab starts at y = 0 on z = 0, the top tab ends at z = 135 with its outside face at y = 135.

## What is modeled

- **Printed and checked:** outline, T, corner rounds and chamfers, every hole and slot with its place, and the bend points of the brace.
- **Scaled from the drawing, approximate:** the bend radii of the angles, 1.3 mm outside and 0.6 mm inside, for both materials.
- **Drawn in the middle without a number, not checked:** the hole row across the strips, the stem of `HPTTD5`, the holes of `HPTBD5` and the upright slots
  of `HPTBS5` and `HPTBD5` across the width.
- **Not checked:** mass, material and surface treatment. The page prints one mass for steel and stainless steel. For `HPTLS5`, `HPTTS5` and `HPTCUL5` it is
  lower than the printed outline and T give for steel; T is drawn as printed.
- **Not modeled:** the screws and nuts of `-SET`.
