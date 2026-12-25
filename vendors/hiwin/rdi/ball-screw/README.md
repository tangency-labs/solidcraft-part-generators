# HIWIN RDI ball screws, ground round double nut with two keyways and internal ball return

`hiwin.rdi.ball-screw` 0.1.0: HIWIN ground ball screws with a preloaded round double nut with two keyways,
nominal diameters 16, 20, 25, 32, 40, 50, 63, 80, 100 mm. Source: HIWIN "Ballscrews Technical Information", form
S99TE22-2009, pp.74-75, 39, 15 and 36. Every row in `data/` cites it. Not made, endorsed or checked by HIWIN.

## Codes

| Code | Part |
| --- | --- |
| `R<diameter>-<lead and turns>-RDI` | the nut alone |
| `R<diameter>-<lead and turns>-RDI-<thread length>-<total length>-<accuracy>` | the nut on its shaft |

Examples: `R32-10T4-RDI`, `R32-10T4-RDI-800-1000-0.018`. `1R` is the same single start screw. Lengths are whole mm. Accuracy is 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023
(mm per 300 mm, grades C0 to C6). The longest shaft comes from Table 4.10, by diameter and grade.
For diameters 50 and 55 in the grades C0 to C3, and from 63 up in C0 to C4, the table asks to consult HIWIN.

Refused, with the reason: models that are not in the table, lengths over Table 4.10, a thread shorter than the nut or longer than the shaft, and
the printed options and note letters D, M, H, L, DIN, E2, R1, C1, C2 and Q1.

## What is modeled

Two bodies, `Nut` and `Screw`, or `Nut` alone. The axis is X. The keyways are on the +Z side.

| Letter | Feature | Where |
| --- | --- | --- |
| D | outside diameter g6 of both nuts | whole length |
| L | length of the double nut, printed +-1.5 | both ends |
| K | length of each keyway over its round ends | side view, one keyway in the left and one in the right half |
| W | width of the keyways, P9 | end view |
| H | depth of the keyways from the outer surface | end view |

- **Printed, each with its own row in the checker:** every letter above, and the side each feature is on.
- **Scaled from the drawing, not a printed dimension:** the distance from each end face to its keyway.
- **Chosen:** the nut stands in the middle of the shaft.
- **Appearance, approximate:** the shaft is a plain cylinder at the nominal diameter, and the nut's bore has the same diameter.
- **Left out:** ball groove, balls, ball return, wipers, end journals (none is printed), edge chamfers, the groove between the two nuts.
- **Two nut diameters in one row:** the larger one is drawn. The catalog calls the smaller one the minimum available and has no code for it.

The full list is `not_guaranteed` in `generator.toml`.
