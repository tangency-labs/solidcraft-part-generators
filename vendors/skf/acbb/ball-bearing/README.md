# SKF single row angular contact ball bearings 72 and 73

269 designations in 66 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 3.1. Every data row in `data/`
cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `7205BEP`, `7205BECBP`, `7205BE-2RZP`, `7324BCBM`. Upper and lower case are the
same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| 72 | pp.406-423 | 36 | 137 |
| 73 | pp.406-423 | 30 | 132 |

Only designations the catalog prints are accepted. Any other code is refused; the refusal lists what SKF prints in that size and
what is made here.

## What is modeled

| Letter | Size | Where it stands |
| --- | --- | --- |
| d | bore | both rims of the bore, where the corners r1,2 of the inner ring begin |
| D | outside diameter | the rims of the outside, where the corners r1,2 (left) and r3,4 (right) begin |
| B | width | the two faces of the rings |
| d1 | outside of the inner ring | at its right face, the side of r3,4 |
| d2 | outside of the inner ring | at its left face, the side of D1 |
| D1 / D2 | bore of the outer ring | at its left face; D2 on the sealed bearings |
| D5 | bore of the outer ring | at its right face, sealed bearings only |
| r1,2 | smallest corner | both ends of the bore and the left end of the outside |
| r3,4 | smallest corner | the right end of the outside, the thin side of the outer ring |
| a | distance to the pressure center | from the left face to a point on the axis; stored, not modeled |

- One-sided, in the drawing seen from the side: left face (x = 0) D1 or D2, d2 and the corner r1,2 of the outer ring; right face
  (x = B) d1, D5 and the corner r3,4.
- Bodies: Inner ring, Outer ring, Balls and cage, all revolved around X with the first face at x = 0.

## Simplified or left out

- The balls, the cage and the seals are one plain ring between the two bearing rings, as appearance: it stands back a quarter of B
  from each face on open bearings and 6 percent on sealed ones. The raceway grooves of both rings are not drawn, and the ring
  touches both of them, so the bearing does not turn.
- The page draws rounded corners and prints the smallest chamfer r. The corners are drawn as straight 45 degree chamfers of
  exactly that size; the real corner is rounded and may be larger.
- The outside of the inner ring runs straight from d2 at one face to d1 at the other, and the bore of the outer ring straight
  between its face diameters: the page prints these diameters at the faces only.
- Open bearings: the bore of the outer ring at the side of the small corner r3,4 is not printed. It is drawn with D1 of the other
  face and never checked.
- The pressure center distance a is printed and stored, not modeled. The contact angle (40 degrees for B, 25 degrees for AC) is
  part of the designation, not of the drawn shape.
- The two designations of one printed line (bearing for universal matching, basic design bearing) are the same drawn part. Matched
  sets (DB, DF, DT) are refused: order and insert the single bearings.
- Clearance, tolerance, grease and heat treatment suffixes (C3, P6, MT33, S1 ...) do not change the drawn shape and are refused:
  the tables print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked.

## Unclear, left as is

- The table does not print the bore of the outer ring at the side of r3,4 for open bearings; it is drawn with D1 and is never
  checked.

Not made, endorsed or checked by SKF.
