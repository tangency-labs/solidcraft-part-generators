# HIWIN DFSV ball screws, ground high lead double start nut with flange and return tubes above the nut

`hiwin.dfsv.ball-screw` 0.1.0: HIWIN ground ball screws with
a high lead nut for two thread starts, with a round flange and return tubes above the nut,
nominal diameters 16, 20, 25, 32, 40 mm. Source: HIWIN "Ballscrews Technical Information", form S99TE22-2009,
pp.87, 39, 15 and 36. Every row in `data/` cites it. Not made, endorsed or checked by HIWIN.

## Codes

| Code | Part |
| --- | --- |
| `2R<diameter>-<lead and turns>-DFSV` | the nut alone |
| `2R<diameter>-<lead and turns>-DFSV-<thread length>-<total length>-<accuracy>` | the nut on its shaft |

Examples: `2R32-32A2-DFSV`, `2R32-32A2-DFSV-800-1000-0.018`. `2R` is the double start that the D of DFSV names. Lengths are whole mm.
Accuracy is 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 (mm per 300 mm, grades C0 to C6). The longest shaft comes from Table 4.10, by diameter and grade.

Refused, with the reason: models that are not in the table, lengths over Table 4.10, a thread shorter than the nut or longer than the shaft, and
the printed options and note letters D, M, H, L, DIN, E2, R1, C1, C2 and Q1.

A code that starts with `R` or `1R` is refused with the right one: DFSV is a double start type (p.39).

## What is modeled

Two bodies, `Nut` and `Screw`, or `Nut` alone. The axis is X. The flange is on the left end of the nut and the oil hole points to +Z.

| Letter | Feature | Where |
| --- | --- | --- |
| D | outside diameter g6 of the barrel | from the flange to the barrel end; no fit length is printed |
| L | length of the nut, flange face to barrel end | both ends |
| F | flange diameter | left end of the nut |
| T | flange thickness | left end of the nut |
| E (BCD) | circle of the bolt holes | the bolt hole nearest to the oil hole is 60 degrees from it |
| W max | width of the return tubes | end view, middle on the line through the oil hole |
| H max | axis to the top of the return tubes | end view, on the oil hole's side; the drawing shows the same on the other side |
| X | bolt hole through the flange | end view, circles on E |
| Y | counterbore of the bolt holes | open in the flange face away from the barrel |
| Z | depth of that counterbore | from the flange face away from the barrel; side view |

- **Printed, each with its own row in the checker:** every letter above, and the side each feature is on.
- **Scaled from the drawing, not a printed dimension:** the oil hole's distance from the flange face and its depth; the length of the return tubes.
- **Chosen:** the nut stands in the middle of the shaft.
- **Appearance, approximate:** the shaft is a plain cylinder at the nominal diameter, and the nut's bore has the same diameter; the 1/8PT oil hole is a plain bore; the return tubes are one block on each side.
- **Left out:** ball groove, balls, ball return, wipers, end journals (none is printed), edge chamfers, the neck behind the flange, the passage from the oil hole to the balls.

The full list is `not_guaranteed` in `generator.toml`.
