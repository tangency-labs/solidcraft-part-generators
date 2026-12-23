# MISUMI angular contact bearings with housings (ABGCB, ABGC)

A flanged bearing housing with a back-to-back pair of angular contact bearings at the flange end and a deep groove ball bearing at the other
end, with its two covers, inner ring spacer and collars, from MISUMI's 2019 US catalog, p.1014 and p.1015. Every data row in `data/` cites
its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><No.>-<cover>-<L>`, as the page's example `ABGC7005-R-100`.

| Field | Values |
| --- | --- |
| type | `ABGCB` (black oxide), `ABGC` (electroless nickel plating) |
| No. | 7002 to 7010 (bore 15 to 50 mm) |
| cover at the angular end | `N` standard, `S` for an oil seal, `R` for an O-ring |
| L | the two printed lengths of the No., 60/75 mm (7002) to 200/250 mm (7010) |

There are 92 codes. `codes.txt` builds all of them. The reader refuses any other code with the reason and, where there is one, the near code.

## What is modeled

- The shaft axis lies along X: x = 0 is the housing face at the deep groove end, x = L the flange face.
- Nine bodies: housing, standard cover (deep groove end), the selected cover, deep groove bearing, two angular contact bearings, inner ring
  spacer and two collars, as drawn in the page's section.
- Flange holes with their counterbores on the outer face, cover screw holes in both faces, the covers with their counterbored holes, and the
  R cover's O-ring groove with its corner radii and chamfers.
- Scaled from the drawing, not printed: the depth of the cover screw holes (1.9 to 4.4 mm; the supplied screws reach 5.1 to 10.1 mm), the
  depth of the S cover's inner recess and the place of the R cover's groove along the axis (`data/scaled.csv`).
- Appearance, approximate: each bearing is one plain ring.
- Not modeled: cover screws, oil seal, O-ring, tolerances, the effective length E, bearing accuracy.

## Left out

- The R cover of 7006 to 7009: page 1015 prints a cover bore Rb of 35, 40, 45 and 50 mm, but the collar that passes through the cover has an
  outer diameter of 40, 45, 50 and 55 mm.

Not made, endorsed or checked by MISUMI.
