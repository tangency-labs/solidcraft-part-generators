# MISUMI press-in extrusion end caps, 5 series

`misumi.hfc.end-cap` 0.1.2: the polyamide caps that close the cut end of a 5 series aluminum extrusion. Source: MISUMI FA catalog 2019 US,
p.2721. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-<color>`, for example `HFC5-4040-B` or `HFC30A5-S`. B is black, S is light gray.

| Types | Extrusion | Outline | Plate |
| --- | --- | --- | --- |
| `HFC5-2020`, `-2040`, `-2060`, `-4040`, `-4060`, `-2525`, `-2550` | HFS5 of the same size | rectangle, R1 (2060: R1.5) | 2.5 (2020, 2525) or 3 |
| `HFC5-404020` | HFS5-404020 | L with 20 wide legs, 6-R1 | 3 |
| `HFC30A5`, `HFC45A5`, `HFC60A5` | HFS30A5-20, HFS45A5-20, HFS60A5-20 | two 20 wide arms at the angle, 4-R1 | 3 |
| `HFCR5-2020` | HFSR5-2020 | 20 x 20 with one R15 corner, 3-R1 | 3 |

That is 12 caps and 24 codes; `codes.txt` builds all of them. One angled cap serves both ends of its extrusion. For HFS5-2080 the page says
to use two HFC5-2040. A code without a color is refused: the page says some products need none, but not which.

## What is modeled

The plate lies from z = 0 (the outer face) to its thickness, the pins point to +z.

- **Printed and checked:** the widths and leg widths, the height of the straight caps, the corner radii, the plate thickness, the angle of the
  angled caps and the pin lengths above the plate (not on `HFC5-2020`). Corner places, except on the slanted arm of an angled cap.
- **Approximate:** the pins' diameters and places (scaled from the drawing). On `HFC5-2020` the printed 5.3 reads two ways, so the shorter
  reading is built: corner pins 2.8 above the plate, center pin 2.4.
- **Not checked:** the reference heights (23.29) and (23.73) and the places on the slanted arm that follow from them, color and material.
- **Left out:** the rounds of the outer face, the pocket and ribs on the pin side, the bores, splits,
  barbs, tapers and narrowed tips of the pins, and the recesses around the pins of the angled caps.
