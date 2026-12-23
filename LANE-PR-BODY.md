# misumi.bssc.ball-screw: MISUMI compact-nut rolled ball screws

Adds the MISUMI rolled ball screws with compact nut, shaft 8 lead 2 and shaft 10 lead 4. Type `BSSC1004-200` or
`BSSCK0802-200-F10-P4.5` and get three bodies: the screw with both machined ends, the nut and the included collar.
Source: MISUMI FA catalog 2019 US, pp.770 and 771 (one spread, one PDF page). No SolidCraft build was run for this branch yet.

## What a user can order

| Code | F and P | L, whole mm | Codes |
| --- | --- | --- | --- |
| `BSSC0802-<L>` | fixed: 7.5 and 4.5 | 100 to 400 | 301 |
| `BSSC1004-<L>` | fixed: 10 and 6 | 150 to 600 | 451 |
| `BSSCK0802-<L>-F<F>-P<P>` | F 8 to 12 with P 4, F 8 to 13 with P 4.5 | 100 to 400 | 3311 |

## Refused, with the reason

- **Every `BSSCK1004` code.** The table prints F 150 to 600 mm for it, the same numbers as L, and the note below the table prints F at most
  3 x P, so at most 18 mm. No F meets both. The refusal names the `BSSC1004` code of the same L.
- **Every alteration of p.771** (NC, RLC, RNC, FC, SZC, KC, KLC, SC, SWC, SGC, TAS): printed, not modeled. The refusal names the code without it.
- F and P on a `BSSC` code, other sizes, L outside the range, fractions of a millimeter.
- `BSSZK1004` and `BSSR1004` stand in the examples of p.771 but in no table of the spread. They are not read here.

## Letters: the feature each one ends at

Directions as the side views draw them: **left = support side, right = fixed side, up = the oil inlet.** The model has the left end face at
x = 0, the right one at x = L, and up is +Z.

### Screw, from left to right

| Printed | 0802 | 1004 | Its lines end at |
| --- | --- | --- | --- |
| L | order | order | the two outermost end faces; both machined ends are inside L |
| 9 | 9 | 9 | left end face to the left shoulder of the threaded part |
| Ø6 -0.002/-0.010 | 6 | 6 | outside of the left journal |
| C0.5 | 0.5 | 0.5 | edge of the left end face |
| 6.8 +0.1/0 | 6.8 | 6.8 | left shoulder to the wall of the ring groove that is **farther** from the shoulder |
| 0.8 +0.1/0 | 0.8 | 0.8 | the two walls of the ring groove, so the groove lies inside the 6.8 |
| Ø5.7 0/-0.06 | 5.7 | 5.7 | floor of the ring groove |
| C | 0.2 | 0.5 | outer edge of the **left** shoulder of the threaded part. The right shoulder has no chamfer label |
| Y | L-46, L-(38.5+F) | L-54, L-(44+F) | left shoulder to right shoulder of the threaded part |
| Ø8, Ø10 | 8 | 10 | crest of the ball thread |
| 7, 8 | 7 | 8 | right shoulder to the free face of the collar (dashed) |
| 22.5, 27 | 22.5 | 27 | free face of the collar to the step between the fine thread and P |
| Ø6, Ø8 | 6 -0.002/-0.007 | 8 -0.002/-0.008 | outside of the bearing seat on the right |
| M6x0.75, M8x1.0 | M6x0.75 | M8x1.0 | the right end of that same seat |
| 7, 9 (upper row) | 7 | 9 | length of the fine thread, back from the step to P |
| C0.5 | 0.5 | 0.5 | edge of the fine thread at the step to P |
| F | 7.5, order | 10 | step to P to the right end face |
| P 0/-0.009 | 4.5, order | 6 | outside of the last journal, right |
| C | 0.3 | 0.5 | edge of the right end face |
| R0.2 or less | - | - | inner corner of both shoulders of the threaded part |

### Nut

| Printed | 0802 | 1004 | Its lines end at |
| --- | --- | --- | --- |
| 22.5, 31 | 22.5 | 31 | left face of the barrel to right face of the flange |
| 16.5, 20 | 16.5 | 20 | left face of the barrel to left face of the flange |
| 6, 11 | 6 | 11 | the two faces of the flange |
| Ø16, Ø22 -0.007/-0.020 | 16 | 22 | outside of the barrel |
| Ø32, 41 | 32 | 41 | the round top and bottom of the flange |
| 19, 25 | 19 | 25 | the two flats, left and right in view X-X |
| Ø24, Ø31 | 24 | 31 | hole circle |
| 30°, 30° | 30 | 30 | hole centers from the upward axis, both ways; the holes below are the mirror image |
| 4-Ø4.5 | 4.5 | 4.5 | four holes through the flange |
| Ø8, depth 4.5 | none | 8, 4.5 | counterbores in the **right** flange face |
| M3x0.5, M4x0.7, depth 6 | M3x0.5 | M4x0.7 | oil inlet, from the **top** of the round flange edge toward the axis |

### Included collar

| Printed | 0802 | 1004 | Its lines end at |
| --- | --- | --- | --- |
| 7, 8 | 7 | 8 | its two faces |
| Ø6, Ø8 +0.1/0 | 6 | 8 | bore |
| Ø9.5, Ø10 ±0.1 | 9.5 | 10 | outside |

## One-sided features

| Feature | Side |
| --- | --- |
| Ring groove, 9 mm journal | left, support side |
| Shoulder chamfer C0.2 or C0.5 | left shoulder only |
| Collar, bearing seat, fine thread, F and P | right, fixed side |
| Nut flange | right of the barrel, toward the fixed side; the RLC picture on p.771 calls this Standard |
| Counterbores, 1004 only | right face of the flange, away from the barrel |
| Oil inlet | top, on the round edge, not on a flat |

## Chosen, scaled or left out

- **Nut position: chosen.** The page prints only the range Y. The nut is drawn in the middle of Y.
- **Oil inlet along the flange: scaled.** Read to 0.01 mm, the drawing has it 3.00 mm (0802) and 5.50 mm (1004) from the left flange face, the
  middle of the flange. Only the nut's own lengths give the scale; the view draws the screw's lengths at scales that disagree with each other
  (against F alone the 0802 value would be 2.6). The tap drill is the thread less its printed pitch and ends at the printed 6 mm; the page draws it deeper without a size.
- **Appearance:** the ball thread is a plain cylinder at Ø8 or Ø10. The page prints the root in parentheses, (7) and (8.4), and no groove form.
  The nut bore is drawn at the same diameter, because the page prints none.
- **Nominal sizes:** the printed limits are not modeled. Those of the journals, the seats and the barrel leave out the nominal value by 0.002
  to 0.007 mm.
- **Left out:** ball groove, return path, corner radii (R0.2 or less), the neck between barrel and flange, the seal recess, edge breaks of the nut.

## Tests

- 25 tests of its own: every sample code against the recipe's own shape, exchanged letters, the mirror image, a reversed nut, and the same verdict
  and message from both code readers. The size table is compared with the catalog PDF (`table-check.pass`); the drawing labels were read by eye.
- Not run: a SolidCraft build, the check records and the preview.

## Questions for the second reader

1. Is the F range of `BSSCK1004` printed as 150 to 600 in your copy too? A correct range would add these codes.
2. Does the 6.8 end at the far wall of the ring groove? The checker relies on it.
3. The side view draws the collar as high as the Ø8 shaft, but its own figure prints Ø9.5. The printed 9.5 is used.
4. Should the collar stay in the part, at the place the page draws dashed? MISUMI packs it loose with the screw.
