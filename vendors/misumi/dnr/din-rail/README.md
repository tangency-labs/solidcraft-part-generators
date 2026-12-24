# MISUMI DIN rails, sensor rails, strip brackets and grounding blocks

`misumi.dnr.din-rail` 0.1.0: the small parts of one catalog spread that hold and ground sensors and controls. Source: MISUMI FA catalog 2019 US,
pp.2178 and 2179 (file 2019_US_2178). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Part | Code | Made |
| --- | --- | --- |
| DIN rail, 27 mm installation surface, for M4 | `DNR274-<L>` | `DNR274-1000` |
| DIN rail, 31 mm installation surface, for M4 or M5 | `DNR314-<L>`, `DNR315-<L>` | `DNR314-1000`, `DNR315-1000` |
| C-shaped sensor rail | `SERCC-<L>` | L 200, 300, 500 |
| Simple strip bracket, round holes or slots | the type alone | `EYST`, `EYSTE` |
| Grounding block with 6 or 12 tapped holes | `ETB6-<M>`, `ETB12-<M>` | M 4, 5, 6 |

**Not made: DIN rails of L 100, 150 and 200.** The page sells them and says they are cut at random positions, so nobody can say where their
slots lie. Their codes are refused with that reason and the code that is made.

Any other code is refused with the reason, in the same words from SolidCraft and from the checker. A missing hyphen (`ETB64`) or a
written letter (`DNR314-L1000`) is answered with the code it stands for.

## What is modeled

Every part lies along the X axis from x = 0 and is centered on y = 0; its mounting face is z = 0.

- **DIN rails** open upward. Printed and checked: length, width 35, opening 24 or 25, installation surface 27 or 31, height, the 1 mm flange, and the
  size, number and place of the slots. DNR315 starts and ends with half a slot, as drawn. 27 and 31 are widths of the mounting face, not of the rail.
  Scaled from the drawing and never checked: the web, the slanted step under each flange and, on the 31 mm types, the side walls and the flare.
  The bends are sharp.
- **Sensor rail.** Printed and checked: 15 x 8, the 1 mm back wall, the 6 mm opening (15 less 4.5 on each side), slot size and pitch. Scaled and never
  checked: side walls, lips, and the place of the first slot, 16.5 mm from the rail end. The far end cuts the last slot open, as drawn.
- **Strip brackets.** Every size is printed and checked, with the volume. They are drawn flat; the page says they can be bent where needed.
- **Grounding blocks.** `ETB3` is refused: the page shows it from the front only and prints no thickness. For `ETB6` and `ETB12` every size is printed and checked, with the volume: the two 3 mm chamfers on the front face, the d holes, and the M threads through
  the full 6 mm. Only the tap drill is approximate; that the d holes go through is taken from their open circles.

Material and surface treatment are stated and never checked.

## Designs

| Design | Types |
| --- | --- |
| `dnr-rail-27` | DNR274 |
| `dnr-rail-31` | DNR314, DNR315 |
| `dnr-sensor-rail` | SERCC |
| `dnr-strip-bracket` | EYST, EYSTE |
| `dnr-grounding-block` | ETB6 |
| `dnr-grounding-block-double` | ETB12 |

The six designs share one code reader; each has its own types table.
