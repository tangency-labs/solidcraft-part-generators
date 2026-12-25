# MISUMI sheet metal plates and brackets for the HFS6 series

`misumi.hptss6.sheet-bracket` 0.1.0: flat and bent plates that join 30 mm aluminum extrusions (HFS6 series, slot 8). Source: MISUMI FA catalog
2019 US, pp.2754 and 2755. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

The printed part number; an `S` in front is 304 stainless steel. `-SET` orders the screws and nuts with it: `HPTSS6-SET`.

| Part number | Shape | Outline | T steel / stainless | Openings |
| --- | --- | --- | --- | --- |
| `HPTSS6`, `SHPTSS6` | strip | 55 x 25 | 3.2 / 3 | 2 holes |
| `HPTSSL6`, `SHPTSSL6` | strip | 115 x 25 | 3.2 / 3 | 4 holes |
| `HPTLS6`, `SHPTLS6` | L plate | 85 x 85, 28 wide | 3.2 / 3 | 4 holes |
| `HPTLD6-50` | wide L plate | 120 x 120, 48 wide | 3.2 | 8 holes, pitch 20 |
| `HPTLD6` | wide L plate | 120 x 120, 58 wide | 3.2 | 8 holes, pitch 30 |
| `HPTCUL6`, `SHPTCUL6` | gusset plate | 120 x 120 | 2.3 / 2 | 4 holes |
| `HPTTS6`, `SHPTTS6` | T plate | 100 x 90, 28 wide | 3.2 / 3 | 4 holes |
| `HPTTD6` | wide T plate | 150 x 120, 58 wide | 3.2 | 8 holes |
| `HPTPS6` | cross plate | 100 x 150, 28 wide | 3.2 | 6 holes |
| `HPTBS6`, `SHPTBS6` | bent angle | 30 x 30, 25 wide | 3.2 / 3 | 1 hole, 1 slot |
| `HPTBD6`, `SHPTBD6` | bent angle | 30 x 30, 55 wide | 3.2 / 3 | 2 holes, 2 slots |
| `HPTBD6-50` | bent angle | 30 x 30, 45 wide | 3.2 | 2 holes, 2 slots |
| `HPTBDW6`, `SHPTBDW6` | bent angle | 60 x 60, 55 wide | 4.5 / 4 | 8 slots |
| `HPTGS6` | diagonal brace | 205 x 205, 28 wide | 3.2 | 4 holes |

The L, T and cross plates have 6.6 mm holes, the others 7 mm holes or slots 7 mm wide, all for M6 screws. The page does not list the set for
`HPTBDW6` and `SHPTBDW6`, so `-SET` is refused for them.

## Not made

The page does not print every size of these parts, and a hole pitch or an outline is not guessed:

| Part number | Missing size |
| --- | --- |
| `HPTSD6`, `SHPTSD6` | the hole pitch across the plate (30 is printed for the other direction only) |
| `HPTLN6`, `SHPTLN6` | the places of the holes in the foot |
| `HPTUL6`, `SHPTUL6` | the end widths beside the slanted edge, and the height of the flange on it |
| `HPTWUL6`, `SHPTWUL6` | the end widths beside the slanted edge |

`SHPTLD6`, `SHPTLD6-50`, `SHPTTD6`, `SHPTPS6`, `SHPTBD6-50` and `SHPTGS6` are not in the catalog; the refusal names the steel part.

## How the parts lie

- Flat plates lie as printed, back at z = 0. The heel of an L plate is at the origin, the square corner of the gusset at the top left, and the bar of a
  T plate at the top.
- Bent angles: the foot runs along +Y and has the round holes (`HPTBS6`, `HPTBD6`, `HPTBD6-50`), the upright runs along +Z and has the slots. Their
  outside faces are z = 0 and y = 0.
- `HPTGS6`: the foot tab starts at y = 0 on z = 0, the top tab ends at z = 205 with its outside face at y = 205.

## What is modeled

- **Printed and checked:** outline, T, corner rounds and chamfers, every hole and slot with its place, and the bend points of the brace.
- **Scaled from the drawing, approximate:** the bend radii of `HPTBS6`, `HPTBD6` and `HPTBDW6`, 1.9 mm outside and 0.9 mm inside, for both materials.
  `HPTBD6-50` is drawn with a sharp bend and modeled so.
- **Drawn in the middle without a number, not checked:** the hole row across the strips, the stem of `HPTTD6`, both arms of `HPTPS6` and its holes across
  them, the foot holes of `HPTBD6` and `HPTBD6-50` and the upright slots of the angles across the width, the foot holes of `HPTGS6` across the width.
- **Not checked:** mass, material and surface treatment. The page prints one mass for steel and stainless steel, and a higher mass for `HPTLD6-50` than
  for the larger `HPTLD6`; T and the outline are drawn as printed.
- **Not modeled:** the screws and nuts of `-SET`.
