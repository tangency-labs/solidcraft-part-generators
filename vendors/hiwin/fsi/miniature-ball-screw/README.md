# HIWIN FSI miniature ground ball screws, complete with both machined ends

`hiwin.fsi.miniature-ball-screw` 0.1.0: HIWIN miniature ground ball screws with a flanged nut (FSI), shaft diameters 6, 8, 10, 12 and 14 mm, leads 1 to 4 mm, as
printed finished screws: nut, fine thread, bearing seat, collar with two flats, and right journal with ring groove. Source: HIWIN "Ballscrews
Technical Information", form S99TE22-2009, pp.88-97 and 39. Every row in `data/` cites it. Not made, endorsed or checked by HIWIN.

## Codes

`R<diameter>-<lead and turns>-FSI-<thread length>-<total length>-0.008`, for example `R8-2T3-FSI-110-168-0.008`. `1R` is the same single start screw.
Only these printed pairs of lengths exist, all with accuracy 0.008 (grade C3):

| Model | Thread length - total length | Page |
| --- | --- | --- |
| `6-1.0T3` | 65-105, 95-135, 125-165 | 88 |
| `8-1.0T3` | 80-138, 110-168, 140-198, 190-248 | 89 |
| `8-1.5T3` | 80-138, 110-168, 140-198, 190-248 | 90 |
| `8-2T3` | 80-138, 110-168, 140-198, 190-248 | 91 |
| `10-2T3` | 100-158, 150-208, 200-258, 250-308 | 92 |
| `10-2.5T3` | 100-158, 150-208, 200-258, 250-308 | 93 |
| `12-2T3` | 110-180, 160-230, 210-280, 260-330, 310-380 | 94 |
| `12-2.5T3` | 110-180, 160-230, 210-280, 260-330, 310-380 | 95 |
| `14-2T3` | 85-166, 135-216, 185-266, 235-316, 335-416 | 96 |
| `14-4T3` | 148-230, 198-280, 248-330, 348-430, 448-530 | 97 |

Refused, with the reason and the printed codes: other lengths and accuracies, a code without lengths, the spellings 6-1T3 and 8-1T3 (the catalog
writes 6-1.0T3 and 8-1.0T3), and the printed options and note letters D, M, H, L, DIN, E2, R1, C1, C2 and Q1. `R14-4T3-FSI` without lengths is
answered by `hiwin.fsi.ball-screw`.

## What is modeled

Two bodies, `Nut` and `Screw`. The axis is X, x = 0 is the end face on the side of the fine thread. All sizes below are printed.

| Feature | Where |
| --- | --- |
| left journal | from x = 0 to the thread step |
| fine thread and bearing seat | from the step to the collar; the thread starts at the step |
| collar, chamfer at its left face | right of the seat |
| two flats of the collar | at its right end, facing +Y and -Y |
| neck | between collar and ball thread; none on 6-1.0T3 |
| ball thread, a plain cylinder at the shaft diameter | up to the right shoulder |
| right journal with ring groove | right end; 6-1.0T3 has a tapped center hole in its right end face instead |
| flange with two flats and bolt holes | left end of the nut; bolt holes 30 degrees from the vertical axis, flats facing +Y and -Y |
| nut barrel | right of the flange |

- **Chosen:** the nut stands in the middle of the ball thread.
- **Appearance, approximate:** the ball thread is a plain cylinder; the bore of the nut has the shaft diameter; the center hole of 6-1.0T3 is as deep
  as its thread and its bore is the thread less its pitch.
- **Left out:** ball groove, balls, ball return, wipers, the neck behind the flange, corner radii, chamfers without a printed size.

The full list is `not_guaranteed` in `generator.toml`.
