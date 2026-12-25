# MISUMI thin, block and plate brackets for 8, 8-45 and 6 series extrusions

`misumi.hblss8.bracket` 0.1.0: the small brackets of the HFS8 and HFS8-45 series, with the block and plate brackets of the HFS6 series. Source: MISUMI FA
catalog 2019 US, pp.2748, 2749, 2786, 2787, 2788, 2824 and 2825. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.
The brackets of the 5 series are in `misumi.hblss.bracket`, the thin brackets of the 6 series in `misumi.hblss6.bracket`.

## Codes

| Code | Part | Size | After the part number |
| --- | --- | --- | --- |
| `HBLSS8`, black `HBLSSB8` | thin bracket, 1 hole in each leg | 30 wide, legs 40 x 40, foot 6 thick | SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLSD8` | thin bracket, 2 holes in each leg | 70 wide, legs 40 x 40, foot 6 thick | the same |
| `HBLSS8-45` | thin bracket, 1 hole in each leg | 20 wide, foot 51, upright 40, 14 thick | SET, SST, SEU, SSU, SEP, SSP |
| `HBLSD8-45` | thin bracket, 2 holes in each leg | 65 wide, foot 51, upright 40, 14 thick | the same |
| `HBLBL6`, `HBLBL8` | block with two crossing counterbored holes | 30 x 20 x 25, 35 x 30 x 35 | the same |
| `HBLPL6-5050`, `HBLPL6-6060` | plate, 4 holes for M8 and 4 for M6 | 90 x 50 x 12, 100 x 60 x 12 | DC10 to DC20 |
| `HBLPL8-8080` | plate, 8 holes for M8 | 140 x 80 x 16 | DC10 to DC20 |

The set codes add screws and nuts and leave the shape as it is, for example `HBLSS8-45-SET`. `-DC12` adds a 12 mm hole in the center of a plate.

## Not made

- `HBLSD8-P`: the page prints no places for its two foot holes along the width, and the picture is not to scale.
- `HBLPL8-9090`: the printed sizes along its length add up to 145 mm, the printed total is 140 mm.
- The angled brackets and the reinforcement struts of these pages: their webs and slots are drawn without sizes. Their codes are not read here.

## How the brackets lie

- Thin: the foot lies on z = 0 and runs along +Y, the back of the upright is y = 0, the width lies about x = 0.
- Block: the first bore opens in the end face x = 0, the second in the top face.
- Plate: the back is z = 0. The inner holes open in the front, the outer ones in the back.

## What is modeled

- **Printed and checked:** all outside sizes, holes, counterbores with the side they open to, walls and the C1 corners.
- **Scaled from the drawing, approximate, never checked:** the upright of `HBLSS8`, `HBLSSB8` (5.8 mm) and `HBLSD8` (6 mm); the back counterbores of
  `HBLPL8-8080` (9, 14 and 9 mm deep, the same as the printed front ones).
- **Worth knowing:** on `HBLPL6-5050` a center hole of DC15 or more cuts into the front counterbores, DC20 also into their through holes. The page prints DC10
  to DC20 for this plate, so it is made.
- **Not modeled:** screws and nuts. **Not checked:** mass, load, material and surface treatment.
