# SKF single direction thrust ball bearings 511 and 512

91 designations in 89 sizes, from the SKF catalog "Rolling bearings" (October 2018), product table 5.1. Every data row in `data/`
cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

SKF's designation, with or without the blanks: `51105`, `51205`, `51230M`, `511/500F`. Upper and lower case are the same.

| Series | Catalog pages (printed) | Sizes | Designations |
| --- | --- | --- | --- |
| 511 | pp.472-481 | 50 | 51 |
| 512 | pp.472-481 | 39 | 40 |

Only designations the catalog prints are accepted. Any other code is refused; the refusal lists what SKF prints in that size and
what is made here.

## What is modeled

| Letter | Size | Where it stands |
| --- | --- | --- |
| d | bore of the shaft washer | the bore of the washer drawn at the top, below its corner |
| D | outside of the housing washer | the outside of the washer drawn at the bottom, above its corner |
| H | height | the two outer faces of the washers |
| d1 | outside of the shaft washer | the outside of the washer drawn at the top |
| D1 | bore of the housing washer | the bore of the washer drawn at the bottom |
| r1,2 | smallest corner | shaft washer: the bore at its outer face; housing washer: the outside at its outer face |

- One-sided: the shaft washer (d, d1, corner at the bore) at the face x = H, the housing washer (D1, D, corner at the outside) at
  the face x = 0.
- Bodies: Housing washer, Shaft washer, Balls and cage, all revolved around X with the first face at x = 0.

## Simplified or left out

- The thickness of the two washers is not printed. It is scaled from the drawing on p.472 against the printed height H (0.3094 of
  H), rounded down to 0.1 mm for each size, and is never checked.
- The balls and the cage are one plain ring between the washers, as appearance; the raceway grooves of the washers are not drawn.
  The bearing does not turn.
- The page draws rounded corners and prints the smallest chamfer r. The corners are drawn as straight 45 degree chamfers of
  exactly that size; the real corner is rounded and may be larger.
- The shaft washer (bore d) lies at x = H and the housing washer (bore D1, always larger than d) at x = 0; the shaft washer
  belongs against the shaft step.
- Only the series 511 and 512 are made. The heavier series 513 and 514, the BA miniature bearings, the double direction bearings
  and the seat washers are outside this generator.
- Clearance, tolerance, grease and heat treatment suffixes (P5, P6 ...) do not change the drawn shape and are refused: the tables
  print the designation without them.
- The load ratings, the fatigue load limit, the speed ratings, the mass, the abutment sizes (da, Da, ra) and the calculation
  factors of the same table are not stored, not modeled and not checked. The minimum load factor A is not stored either.

## Unclear, left as is

- The table prints no washer thickness. It is scaled from the drawing on p.472: 254 of 821 pixels of the height at 2400 dpi.

Not made, endorsed or checked by SKF.
