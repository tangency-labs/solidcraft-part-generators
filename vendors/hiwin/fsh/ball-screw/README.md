# HIWIN FSH ball screws, ground high lead single nut with flange and end caps

`hiwin.fsh.ball-screw` 0.1.0: HIWIN ground ball screws with
a high lead single nut with a flange with two flats and end caps,
nominal diameters 20, 25, 32, 40, 50 mm. Source: HIWIN "Ballscrews Technical Information", form S99TE22-2009,
pp.86, 39, 15 and 36. Every row in `data/` cites it. Not made, endorsed or checked by HIWIN.

## Codes

| Code | Part |
| --- | --- |
| `R<diameter>-<lead and turns>-FSH` | the nut alone |
| `R<diameter>-<lead and turns>-FSH-<thread length>-<total length>-<accuracy>` | the nut on its shaft |

Examples: `R32-32S2-FSH`, `R32-32S2-FSH-800-1000-0.018`. `1R` is the same single start screw. Lengths are whole mm.
Accuracy is 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 (mm per 300 mm, grades C0 to C6). The longest shaft comes from Table 4.10, by diameter and grade.
For diameters 50 and 55 in the grades C0 to C3, and from 63 up in C0 to C4, the table asks to consult HIWIN.

Refused, with the reason: models that are not in the table, lengths over Table 4.10, a thread shorter than the nut or longer than the shaft, and
the printed options and note letters D, M, H, L, DIN, E2, R1, C1, C2 and Q1.

Five printed models are refused:

- `16-16S2`, `16-16S4` and `20-20S2` stand twice in the table, each time with another nut.
- `15-20S1` has another flange on the page of the finished screw (p.145).
- `32-32S4` has the same number, 74, for the flange diameter and the hole circle.

## What is modeled

Two bodies, `Nut` and `Screw`, or `Nut` alone. The axis is X. The longer side of the nut, S, points to +X and the oil hole to +Z.

| Letter | Feature | Where |
| --- | --- | --- |
| D | nut diameter: g6 on the longer side, without a fit on the shorter side | both sides of the flange |
| L | length of the nut without the screw heads | both ends |
| F | flange diameter | the two round sides, top and bottom of the end view |
| T | flange thickness | both sides of the flange |
| E (BCD) | circle of the bolt holes | 30 degrees to each side of the oil hole, and of the point opposite to it |
| H | width over the two flats of the flange | left and right side of the end view, a quarter turn from the oil hole |
| X | bolt hole through the flange, no counterbore | end view, circles on E |
| S | length of the fit side | from the right side of the flange to the right end of the nut |
| M | how far the heads of the end cap screws stand out | both ends of the nut; left out |

- **Printed, each with its own row in the checker:** every letter above except M, and the side each feature is on.
- **Scaled from the drawing, not a printed dimension:** the oil hole's distance from the left face of the flange and its depth.
- **Chosen:** the nut stands in the middle of the shaft.
- **Appearance, approximate:** the shaft is a plain cylinder at the nominal diameter, and the nut's bore has the same diameter.
- **Left out:** ball groove, balls, ball return, wipers, end journals (none is printed), edge chamfers, the undercut beside the flange, the end caps with their screw heads (M), the passage from the oil hole to the balls.

The full list is `not_guaranteed` in `generator.toml`.
