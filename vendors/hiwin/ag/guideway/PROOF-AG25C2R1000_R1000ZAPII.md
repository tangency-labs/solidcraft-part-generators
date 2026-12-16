# Proof: AG25C2R1000/R1000ZAPII

Generator `hiwin.ag.guideway` 0.1.4, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ag-25c/, the way a user gets it.

Source: HIWIN G99TE24-2410 p.210.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof AG25C2R1000/R1000ZAPII    # writes .proof/AG25C2R1000_R1000ZAPII/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Block 1 X carriage H3 side screw 1 from the other rail base; Block 1 X carriage H3 side screw 2 from the other rail base; Block 1 Y carriage H3 side screw 1 from the other rail base; Block 1 Y carriage H3 side screw 2 from the other rail base; Block 2 X carriage H3 side screw 1 from the other rail base; Block 2 X carriage H3 side screw 2 from the other rail base; Block 2 Y carriage H3 side screw 1 from the other rail base; Block 2 Y carriage H3 side screw 2 from the other rail base; Block 3 X carriage H3 side screw 1 from the other rail base; Block 3 X carriage H3 side screw 2 from the other rail base; Block 3 Y carriage H3 side screw 1 from the other rail base; Block 3 Y carriage H3 side screw 2 from the other rail base; Block 4 X carriage H3 side screw 1 from the other rail base; Block 4 X carriage H3 side screw 2 from the other rail base; Block 4 Y carriage H3 side screw 1 from the other rail base; Block 4 Y carriage H3 side screw 2 from the other rail base. Declared gaps (shown, not counted as matching): block mass (kg); rail mass per length (kg/m). Listed differences and gaps: 4.

## Outline against the drawing

Ours to source: max 0.503 mm. Catalog lines not modeled: max 0.503 mm (source to ours; 6231 samples). Source to ours: 95 % within 0.365 mm, mean 0.1111 mm. The drawing's line is 0.54 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 23 | - | 23 | +0.000 | 0.005 | match | Printed p.210 value |
| HR | 1 | 22 | - | 22 | +0.000 | 0.005 | match | Printed p.210 value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 435.840 mm², Iu 18605.2 mm⁴, Iv 15122.4 mm⁴ (exact integrals over 28 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Drawing x/y scale ratio 1.0124 from the printed WR and HR.
2. Rail side profile and ball grooves are drawn-only values (half line width 0.27 mm).
3. Each drawing axis is calibrated independently; the stroke band uses the larger axis conversion.
4. The relief notch drawn in the middle of the AG25 rail base is not modeled; no full outline match is claimed.

## The generator's spec check on the inserted part (956 of 956 pass, 16 declared source conflicts, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| GAP | block mass (kg) | not published | not checked | - | S210 p.210 |
| GAP | rail mass per length (kg/m) | not published | not checked | - | S210 p.210 |
| PASS | one body X rail 1 | 1 | 1 | - | S203 p.203 |
| PASS | one body X rail 2 | 1 | 1 | - | S203 p.203 |
| PASS | one body Y rail 1 | 1 | 1 | - | S203 p.203 |
| PASS | one body Y rail 2 | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 1 | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 2 | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 3 | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 4 | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 1 X nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 1 Y nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 2 X nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 2 Y nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 3 X nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 3 Y nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 4 X nipple | 1 | 1 | - | S203 p.203 |
| PASS | one body Block 4 Y nipple | 1 | 1 | - | S203 p.203 |
| PASS | unexpected bodies | 0 | 0 | - | S203 p.203 |
| PASS | X rail 1 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 WR | 23 | 23.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 HR | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D hole count | 17 | 17 | - | S209 p.209 |
| PASS | X rail 1 hole 1 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 D P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d hole count | 17 | 17 | - | S209 p.209 |
| PASS | X rail 1 hole 1 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 14 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 15 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 16 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 17 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 d P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 WR | 23 | 23.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 HR | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D hole count | 17 | 17 | - | S209 p.209 |
| PASS | X rail 2 hole 1 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 D P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d hole count | 17 | 17 | - | S209 p.209 |
| PASS | X rail 2 hole 1 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 14 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 15 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 16 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 17 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 d P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 WR | 23 | 23.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 HR | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D hole count | 17 | 17 | - | S209 p.209 |
| PASS | Y rail 1 hole 1 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 D centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 D P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d hole count | 17 | 17 | - | S209 p.209 |
| PASS | Y rail 1 hole 1 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 14 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 15 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 16 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 d centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 17 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 d P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 WR | 23 | 23.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 HR | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D hole count | 17 | 17 | - | S209 p.209 |
| PASS | Y rail 2 hole 1 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 D | 11 | 11.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 D centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 h | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 h position | 22 | 22.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 D P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d hole count | 17 | 17 | - | S209 p.209 |
| PASS | Y rail 2 hole 1 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 14 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 15 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 16 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 d | 7 | 7.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 d centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 bore depth | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 17 bore depth position | 13 | 13.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 d P 1 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 2 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 3 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 4 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 5 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 6 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 7 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 8 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 9 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 10 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 11 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 12 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 13 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 14 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 15 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 16 | 60 | 60.0000 | +-0.005 | S210 p.210 |
| PASS | assembly H rail pair 1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | assembly H rail pair 2 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 1 L along X | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 L along Y | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage rail centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 X carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 X carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage nipple seat | 394 | 394.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage rail centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 Y carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 Y carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage nipple seat | 394 | 394.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 2 L along X | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 L along Y | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage rail centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 X carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 X carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage nipple seat | 522 | 522.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage rail centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 Y carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 Y carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage nipple seat | 394 | 394.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 3 L along X | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 L along Y | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage rail centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 X carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 X carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage nipple seat | 394 | 394.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage rail centered | 436 | 436.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 Y carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 Y carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage nipple seat | 522 | 522.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 4 L along X | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 L along Y | 84 | 84.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage rail centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 X carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 X carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage nipple seat | 522 | 522.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage rail centered | 564 | 564.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage H1 | 5.5 | 5.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage L1 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage C4 | 52 | 52.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B | 34 | 34.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B1 left | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B1 right | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage N | 40.5 | 40.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage L2 | 46.4 | 46.4000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage C3 | 16.2 | 16.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage K1 1 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K1 2 | 4.2 | 4.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage H2 end port | 30 | 30.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 Y carriage H3 side screw 1 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 Y carriage H3 side screw 2 from the other rail base | 31 | 39.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage nipple seat | 522 | 522.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage nipple height | 30 | 30.0000 | +-0.005 | S210 p.210 |
| PASS | unique body names | 16 | 16 | - | S203 p.203 |

## Pictures (ours only)

![proof-ag25c2r1000-r1000zapii-section.png](shots/proof-ag25c2r1000-r1000zapii-section.png)
![proof-ag25c2r1000-r1000zapii-part.png](shots/proof-ag25c2r1000-r1000zapii-part.png)
![proof-ag25c2r1000-r1000zapii-block.png](shots/proof-ag25c2r1000-r1000zapii-block.png)

`proof-ag25c2r1000-r1000zapii-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
