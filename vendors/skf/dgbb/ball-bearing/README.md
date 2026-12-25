# SKF single row deep groove ball bearings 60, 62 and 63

345 designations in 136 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 1.1. Every data row in
`data/` cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `6205`, `6205-2Z`, `6006-2RS1`, `62/28`, `6203ETN9`. Upper and lower case are the
same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| 60 | pp.260-307 | 53 | 128 |
| 62 | pp.260-303 | 46 | 119 |
| 63 | pp.260-301 | 37 | 98 |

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
- The outside of the inner ring and the bore of the outer ring are printed at the faces of the rings (d1 or d2, D1 or D2) and are
  drawn straight from face to face.
- Made: the open bearings and the closures 2Z and 2RS1 of the series 60, 62 and 63, with the cages the table prints for them.
  Refused with the reason: the RSH, RSL and RZ seals, bearings capped on one side, the wide series 622, 623 and 630, and the N1
  bearings, whose locating slot is printed but not modeled.
- Clearance, tolerance, grease and heat treatment suffixes (C3, P6, MT33, S1 ...) do not change the drawn shape and are refused:
  the tables print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked.

## Unclear, left as is

- For many sizes up to a bore of 60 mm the table prints the seal RSH and not RS1, for example 6205-2RSH. The RSH bearings are
  refused, although their ring sizes are printed in the same way.

Not made, endorsed or checked by SKF.
