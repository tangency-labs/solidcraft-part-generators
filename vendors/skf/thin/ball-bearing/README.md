# SKF thin section deep groove ball bearings 618 and 619

241 designations in 131 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 1.1. Every data row in
`data/` cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `61804`, `61804-2RS1`, `61902-2Z`, `618/500MA`. Upper and lower case are the same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| 618 | pp.260-307 | 70 | 125 |
| 619 | pp.260-307 | 61 | 116 |

Only designations the catalog prints are accepted. Any other code is refused; the refusal lists what SKF prints in that size and
what is made here. Printed designations that are not made are listed in `data/not_made.csv` with the reason.

## What is modeled

| Letter | Size | Where it stands |
| --- | --- | --- |
| d | bore | both rims of the bore, where the corners r1,2 of the inner ring begin |
| D | outside diameter | both rims of the outside, where the corners r1,2 of the outer ring begin |
| B | width | the two faces of the rings |
| d1 / d2 | outside of the inner ring | at its faces, both sides alike; the table prints one and a dash for the other |
| D1 / D2 | bore of the outer ring | at its faces, both sides alike; the table prints one and a dash for the other |
| r1,2 | smallest corner | all four corners: both ends of the bore and both ends of the outside |

- No feature is one-sided: both sides of the bearing are printed alike.
- Bodies: Inner ring, Outer ring, Balls and cage, all revolved around X with the first face at x = 0.

## Simplified or left out

- The balls, the cage and the shields or seals are one plain ring between the two bearing rings, as appearance: it stands back a
  quarter of B from each face on open bearings and 6 percent on capped ones. The raceway grooves of both rings are not drawn, and
  the ring touches both of them, so the bearing does not turn.
- The page draws rounded corners and prints the smallest chamfer r. The corners are drawn as straight 45 degree chamfers of
  exactly that size; the real corner is rounded and may be larger.
- The corner r is drawn as printed for that very designation. The table prints different corners for some designations of one size
  (61804, 61805, 61806, 61828, 61830, 61856 and 61915); compare the shaft and housing fillet with the bearing before use.
- The outside of the inner ring and the bore of the outer ring are printed at the faces of the rings (d1 or d2, D1 or D2) and are
  drawn straight from face to face.
- Refused with the reason: 61808-2RS1, printed among the bearings for d 15 though its number says d 40; 61922 MA, whose printed D2
  is smaller than its bore; and the bearing with an N1 locating slot, which is printed but not modeled.
- Clearance, tolerance, grease and heat treatment suffixes (C3, P6, MT33, S1 ...) do not change the drawn shape and are refused:
  the tables print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked.

## Unclear, left as is

- The table prints different corners r1,2 for designations of one size: 61804, 61805, 61806, 61828, 61830, 61856 and 61915. Each
  is drawn as printed.
- 61808-2RS1 stands among the rows for d 15 on p.268; its number and the other 61808 rows on p.276 say d 40. It is refused.
- 61922 MA prints D2 81.5 with d 110 on p.293. It is refused.

Not made, endorsed or checked by SKF.
