# MISUMI thin, block and plate brackets and reinforcement struts for 5 series extrusions

`misumi.hblss.bracket` 0.1.0: brackets for the HFS5 series (slot 6). Source: MISUMI FA catalog 2019 US, p.2700 and p.2701. Every data row
in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Part | Size | Alterations |
| --- | --- | --- | --- |
| `HBLSS5`, black `HBLSSB5` | thin bracket, 1 hole in each leg | 14 wide, legs 20 x 20 x 3 | SET, SST, SEU, SSU, SEP, SSP; black: SET, SEU, SEP |
| `HBLSD5`, black `HBLSDB5` | thin bracket, 2 holes in each leg | 34 wide, legs 20 x 20 x 3 | the same |
| `HBLST5` | thin bracket, 3 holes in each leg | 54 wide, legs 20 x 20 x 3 | P, SET, SST, SEU, SSU, SEP, SSP |
| `HBLBL5` | block bracket, two crossing counterbored holes | 25 x 14 x 20 | SET, SST, SEU, SSU, SEP, SSP |
| `HFBL5-2020-<L>`, `HFBL5-2040-<L>`, `HFBL5-4020-<L>` | strut cut at 45 degrees | L 100 to 500 mm, 1 mm steps | SET, SST, SEU, SSU, SEP, SSP |
| `HBLPL5-4040` | plate bracket, 8 counterbored holes | 80 x 40 x 9 | DC10 to DC20: a center hole |

The sets of the black brackets come with black HCBMTB screws instead of CBM5-8 (p.2700).

One alteration per code. That is 37 thin and block codes, 8,421 strut codes and 12 plate codes. `L` is the outer leg of the triangle the strut
closes; its long edge is 1.414 times that. Any other code is refused with the reason, in the same words from SolidCraft and from the checker,
and with the code meant if a hyphen, `L` or `4040` is missing.

- `HBLSP5`, the stainless bracket with slot tabs, is not made: the page prints the depth of the tabs (0.9 mm) but not their width, length or
  position.
- `HBLSD5-P` is refused: the text beside alteration P names HBLSD5, but its table, its 54 mm drawing and the application example give it for
  HBLST5.
- `-C` and `-SEC` on the struts are refused: the part number key names them, but no table of the page says what they are.

## Left and right

Stand at the inside of the corner with the foot of `HBLST5-P` pointing toward you: its upright holes are 22 and 42 mm from your left end face
(+X), and each foot hole is nearer that end than the upright hole beside it. Every other part of this generator is its own mirror image.

## What is modeled

- **Printed and checked:** all outside sizes, hole and counterbore sizes and positions, the 3 mm foot, the closed end of the block, the 45 degree
  ends and L of the struts, the corner chamfers of the plate, and which side each counterbore opens to.
- **Scaled from the drawing, approximate, never checked:** the thickness of the upright (3 mm); the foot holes of `HBLST5-P` (11.9 and 31.8 mm
  from the far left end); the wall under the vertical bore of `HBLBL5` (3 mm); the distance between the hole rows of `HFBL5-2040` (19.8 mm);
  the depth of the back counterbores of `HBLPL5` (5.5 mm). Each is the smallest result against every printed length in that direction, rounded
  down to 0.1 mm (`data/scaled.csv`).
- **Drawn alike:** the back counterbores of `HBLPL5` take the diameters printed at the front ones; the page gives M5 for both.
- **Left out:** the slots and core holes of the struts, since the page does not name the extrusion they are cut from. Screws and nuts are
  stated in the properties only. Mass and load are in `data/types.csv` and are not checked.
