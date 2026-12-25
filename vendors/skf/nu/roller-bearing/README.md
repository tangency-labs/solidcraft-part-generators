# SKF single row cylindrical roller bearings NU 2 and NU 3

223 designations in 69 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 6.1. Every data row in `data/`
cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `NU205ECP`, `NU310ECML`, `NU248MA`, `NU205ECPHA`. Upper and lower case are the
same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| NU 2 | pp.516-545 | 36 | 118 |
| NU 3 | pp.516-543 | 33 | 105 |

Only designations the catalog prints are accepted. Any other code is refused; the refusal lists what SKF prints in that size and
what is made here. Printed designations that are not made are listed in `data/not_made.csv` with the reason.

## What is modeled

| Letter | Size | Where it stands |
| --- | --- | --- |
| d | bore | both rims of the bore of the inner ring, where the corners r3,4 begin |
| D | outside diameter | both rims of the outside of the outer ring, where the corners r1,2 begin |
| B | width | the two faces of the rings |
| F | raceway on the inner ring | the outside of the inner ring, which has no flange |
| D1 | bore of the outer ring | at its two flanges |
| r1,2 | smallest corner | both ends of the outside of the outer ring |
| r3,4 | smallest corner | both ends of the bore of the inner ring |
| s | axial displacement | how far one ring may shift; stored, not modeled |

- No feature is one-sided: both sides of an NU bearing are printed alike.
- Bodies: Inner ring, Outer ring, Rollers and cage, all revolved around X with the first face at x = 0.

## Simplified or left out

- The rollers and the cage are one plain ring between the raceway F and the flange bore D1, as appearance: it stands back a tenth
  of B from each face. The raceway between the flanges of the outer ring has no printed size and is not drawn. The bearing does
  not turn.
- The page draws rounded corners and prints the smallest chamfer r. The corners are drawn as straight 45 degree chamfers of
  exactly that size; the real corner is rounded and may be larger.
- The page draws the ends of the inner ring raceway slightly tapered, without a size. The outside of the inner ring is drawn
  straight, with F over its whole width.
- The rings are drawn face to face. The axial displacement s, by which one ring may shift against the other, is printed and
  stored, not modeled.
- Only NU bearings of the series 2 and 3 are made. The wide series 22, 23 and the larger ones of the same tables are refused with
  the reason; NJ, NUP and N bearings and HJ angle rings are outside this generator.
- A designation with another standard cage of the table (note 1: NU ECP becomes NU ECML) is the same drawn part: the cage is not
  drawn.
- Clearance, tolerance, grease and heat treatment suffixes (C3, P6, S1 ...) do not change the drawn shape and are refused: the
  tables print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked.

## Unclear, left as is

- The raceway in the outer ring, between its two flanges, has no printed diameter. The bore of the outer ring is drawn with the
  flange bore D1 over its whole width.

Not made, endorsed or checked by SKF.
