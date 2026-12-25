# SKF needle roller bearings with machined rings NA 49

39 designations in 28 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 7.4. Every data row in `data/`
cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `NA4905`, `NA4905.2RS`, `NA49/22`, `NA4913`. Upper and lower case are the same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| NA 49 | pp.636-645 | 28 | 39 |

Only designations the catalog prints are accepted. Any other code is refused; the refusal lists what SKF prints in that size and
what is made here.

## What is modeled

| Letter | Size | Where it stands |
| --- | --- | --- |
| d | bore | both rims of the bore of the inner ring, where the corners r1,2 begin |
| D | outside diameter | both rims of the outside of the outer ring, where the corners r1,2 begin |
| B | width | the two faces of the inner ring |
| C | width of the outer ring | its two faces; printed for the sealed bearings only |
| F | raceway on the inner ring | the outside of the inner ring |
| r1,2 | smallest corner | both ends of the bore and both ends of the outside |
| s | axial displacement | how far the inner ring may shift; stored, not modeled |

- No feature is one-sided: both sides are printed alike.
- Bodies: Inner ring, Outer ring with needle set, all revolved around X with the first face at x = 0.

## Simplified or left out

- The outer ring, its flanges, the needle rollers, the cage and the seals are one solid ring from the raceway F to the outside D,
  as appearance: the page prints no size inside the outer ring. The bearing does not turn.
- The page draws rounded corners and prints the smallest chamfer r. The corners are drawn as straight 45 degree chamfers of
  exactly that size; the real corner is rounded and may be larger.
- The lubrication groove and holes that the page draws in the rings have no printed size and are not modeled.
- Sealed bearings (.2RS): the outer ring has the printed width C and is drawn in the middle of the wider inner ring. The table
  prints a dash for C of the open bearings; their two rings are drawn equally wide, as the page shows them.
- The axial displacement s, by which the inner ring may shift, is printed and stored, not modeled.
- Only the series NA 49 is made. NA 69, NKI, NKIS and the bearings without an inner ring (RNA) are outside this generator.
- Clearance, tolerance, grease and heat treatment suffixes (C3, P6, S1 ...) do not change the drawn shape and are refused: the
  tables print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked.

## Unclear, left as is

- The outer ring, needles and cage are one body because no size inside the outer ring is printed.

Not made, endorsed or checked by SKF.
