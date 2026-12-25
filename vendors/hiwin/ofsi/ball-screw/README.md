# HIWIN OFSI ball screws, ground single nut with offset lead preload, flange and internal ball return

`hiwin.ofsi.ball-screw` 0.1.0: HIWIN ground ball screws with a single nut with offset lead preload and a round flange,
nominal diameters 20, 25, 32, 36, 40, 50, 63 mm. Source: HIWIN "Ballscrews Technical Information", form
S99TE22-2009, p.85, 39, 15 and 36. Every row in `data/` cites it. Not made, endorsed or checked by HIWIN.

## Codes

| Code | Part |
| --- | --- |
| `R<diameter>-<lead and turns>-OFSI` | the nut alone |
| `R<diameter>-<lead and turns>-OFSI-<thread length>-<total length>-<accuracy>` | the nut on its shaft |

Examples: `R32-10T3-OFSI`, `R32-10T3-OFSI-800-1000-0.018`. `1R` is the same single start screw. Lengths are whole mm. Accuracy is 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023
(mm per 300 mm, grades C0 to C6). The longest shaft comes from Table 4.10, by diameter and grade.
For diameters 50 and 55 in the grades C0 to C3, and from 63 up in C0 to C4, the table asks to consult HIWIN.

Refused, with the reason: models that are not in the table, lengths over Table 4.10, a thread shorter than the nut or longer than the shaft, and
the printed options and note letters D, M, H, L, DIN, E2, R1, C1, C2 and Q1.

`R63-6T3-OFSI` is drawn as printed, though its row looks like that of a six circuit nut: L is 121 against 96 for `63-6T4`, with the load ratings of `63-6T6` on p.73.

## What is modeled

Two bodies, `Nut` and `Screw`, or `Nut` alone. The axis is X. The flange is on the left end of the nut and the oil hole points to +Z.

| Letter | Feature | Where |
| --- | --- | --- |
| D | fit diameter g6 next to the flange | flange side of the barrel |
| L | length of the nut, flange face to barrel end | both ends |
| F | flange diameter | left end of the nut |
| T | flange thickness | left end of the nut |
| E (BCD) | circle of the bolt holes | the bolt hole nearest to the oil hole is 30 degrees from it |
| X | bolt hole through the flange | end view, circles on E |
| Y | counterbore of the bolt holes | open in the flange face away from the barrel |
| Z | depth of that counterbore | from the flange face away from the barrel; side view |
| S | length of the fit diameter | starts at the barrel side of the flange |

- **Printed, each with its own row in the checker:** every letter above, and the side each feature is on.
- **Printed, drawn in the middle of its limits:** the barrel behind S, D -0.1/-0.3.
- **Scaled from the drawing, not a printed dimension:** the oil hole's distance from the flange face and its depth.
- **Chosen:** the nut stands in the middle of the shaft.
- **Appearance, approximate:** the shaft is a plain cylinder at the nominal diameter, and the nut's bore has the same diameter; 1/8PT oil holes are plain bores.
- **Left out:** ball groove, balls, ball return, wipers, end journals (none is printed), edge chamfers, the neck behind the flange, the passage from the oil hole to the balls.

The full list is `not_guaranteed` in `generator.toml`.
