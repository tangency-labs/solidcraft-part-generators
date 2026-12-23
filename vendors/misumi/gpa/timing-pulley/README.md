# MISUMI GPA 2GT timing pulleys

Version 0.1.4: GPA high torque timing pulleys for 2 mm pitch GT2 (MISUMI's "2GT") belts, A shape (flanged, no hub), from
MISUMI's 2019 US catalog, as used in Voron printers. Every data row in `data/` cites its source in `sources.toml`. No MISUMI
CAD or images are included.

## Codes

`GPA<teeth>GT2<belt>-A-H<d>`: the number of teeth, the belt width code, the A shape, and the H (round hole) shaft bore d in
millimeters. The catalog's own example is `GPA32GT2060-A-H8`. The three hyphens are required.

| Field | Values | Page |
| --- | --- | --- |
| teeth | 14 15 16 18 20 21 22 24 25 26 28 30 32 34 36 38 40 44 48 50 60 | 2019 US p.1340 |
| belt | `040` (4 mm belt, A 5, W 8.3), `060` (6 mm, A 7, W 10.3), `090` (9 mm, A 10, W 13.3) | p.1340 |
| d | whole millimeters in the catalog's A shape, H round hole list for that tooth count (for 20 teeth: 4, 5, 6) | p.1340 |

158 bore choices times 3 belt widths: 474 codes. `codes.txt` builds a sample (every tooth count at its smallest and largest bore, plus
a middle bore at the other two widths); `tests/test_misumi_gpa.py` reads every offered code. A code the page does not print is refused
with the printed list.

## Voron rows covered

- GT2 20T pulley, 5 mm bore, 6 mm wide: `GPA20GT2060-A-H5`.
- GT2 20T pulley, 5 mm bore, 9 mm wide: `GPA20GT2090-A-H5`.

Both are the page's flanged pulley without a hub (A shape): MISUMI does not sell a 20 tooth 2GT pulley with a hub (the B shape
starts at 22 teeth) and prints no set screw for an A shape of 21 teeth or fewer.

Not covered, because the 2019 US catalog does not print them (the offered-codes check):

- GT2 16T pulley with a 5 mm bore: the page prints only 3 and 4 mm bores for 16 teeth.
- GT2 80T pulley: the page stops at 60 teeth.
- GT2 20T toothed idler, 6 mm and 9 mm: the page of MISUMI's flanged idlers with teeth (p.1425) prints 2GT idlers with 5 mm bearing
  bores only for 30 teeth (AGTFW, belts GT2040, GT2060 and GT2090) and a 40 tooth center-bearing idler with a 6 mm bore; no 20 tooth
  2GT idler is printed. They are left out of this generator.

## What is modeled

- One revolved body along X from x = 0 to x = W, the axis through the origin: the tooth zone of length A at the printed O.D.,
  starting 1.65 mm from each end; a flange of the printed diameter F and thickness 1.0 directly against each end of it; and outside
  each flange the shoulder of the printed diameter E that carries it. W = A + 2 x 1.65.
- Printed and checked: W, F, O.D., E, the bore d, the flange thickness, the 1.65 mm and the clear width A between the flanges. The pitch diameter P.D. is printed and is in the
  part's description.
- Appearance, approximate (never checked): the teeth (a plain cylinder at O.D.) and the flange rim (straight; the drawing
  slants it outward to W, so the outer face of the straight disc lies 0.65 mm inside W). The shoulder E ends at W; the drawing shows
  its end face about 0.3 mm inside W without a dimension. The printed tooth groove drawing is not modeled. See `data/appearance.csv`.

## Left out

The B shape (with a hub) and its dimensions D and L, the P (round hole and tap), N, C, V, F and Y bore specifications, the inch
bores, the 4.5 and 6.35 mm bores, the 1.5GT type, the K shape of the 2 mm PowerGrip type on the next page, the stainless and steel
variants GPB, GPK, GPT, GPM and GPP and all alterations. The 2019 US catalog is the newest edition MISUMI serves as a text PDF;
its current product pages are script-rendered without table text.

- **0.1.1, changed:** a bore with a leading zero (`GPA20GT2060-A-H05`) is refused by the checker as SolidCraft already refused it.
- **0.1.2, changed:** a code that lacks one hyphen is refused with the code it stands for (`GPA20GT2060A-H5: did you mean GPA20GT2060-A-H5?`), in the same
  words from SolidCraft and the checker. No accepted code changed.
- **0.1.3, corrected:** each flange lies directly against the teeth, as drawn on p.1340, so the clear width between the flanges is the
  printed A (5, 7 or 10 mm). Before, a 0.65 mm wide groove of diameter E lay between flange and teeth and the gap was 1.3 mm too wide.
  E is now the shoulder outside the flange. No accepted code changed.
- **0.1.4, citation:** the 2GT idler tables that this README names are on p.1425, not p.1424. No part or accepted code changed.

Not made, endorsed or checked by MISUMI.
