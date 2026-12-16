# Proof: AG30C2R1000/R1000Z0PII

Generator `hiwin.ag.guideway` 0.1.4, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ag-30c/, the way a user gets it.

Source: HIWIN G99TE24-2410 p.210.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof AG30C2R1000/R1000Z0PII    # writes .proof/AG30C2R1000_R1000Z0PII/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the AG25 drawing for AG30; the overlay is not to scale for this size (printed p.210). Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Block 1 X carriage H3 side screw 1 from the other rail base; Block 1 X carriage H3 side screw 2 from the other rail base; Block 1 Y carriage H3 side screw 1 from the other rail base; Block 1 Y carriage H3 side screw 2 from the other rail base; Block 2 X carriage H3 side screw 1 from the other rail base; Block 2 X carriage H3 side screw 2 from the other rail base; Block 2 Y carriage H3 side screw 1 from the other rail base; Block 2 Y carriage H3 side screw 2 from the other rail base; Block 3 X carriage H3 side screw 1 from the other rail base; Block 3 X carriage H3 side screw 2 from the other rail base; Block 3 Y carriage H3 side screw 1 from the other rail base; Block 3 Y carriage H3 side screw 2 from the other rail base; Block 4 X carriage H3 side screw 1 from the other rail base; Block 4 X carriage H3 side screw 2 from the other rail base; Block 4 Y carriage H3 side screw 1 from the other rail base; Block 4 Y carriage H3 side screw 2 from the other rail base. Declared gaps (shown, not counted as matching): block mass (kg); rail mass per length (kg/m). Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 3.128 mm. Catalog lines not modeled: max 0.595 mm (source to ours; 5829 samples). Source to ours: 95 % within 0.461 mm, mean 0.1352 mm. HIWIN prints the AG25 drawing for AG30; the overlay is not to scale for this size (printed p.210).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 28 | - | 28 | +0.000 | 0.005 | match | Printed p.210 value |
| HR | 1 | 26 | - | 26 | +0.000 | 0.005 | match | Printed p.210 value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 627.062 mm², Iu 37386.8 mm⁴, Iv 32245.4 mm⁴ (exact integrals over 28 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Drawing x/y scale ratio 0.9820 from the printed WR and HR.
2. Rail side profile and ball grooves are drawn-only values (half line width 0.27 mm).
3. Each drawing axis is calibrated independently; the stroke band uses the larger axis conversion.
4. The relief notch drawn in the middle of the AG25 rail base is not modeled; no full outline match is claimed.
5. AG30 has no end view of its own: the AG25C view is scaled to AG30 WR and HR; diagnostic only.

## The generator's spec check on the inserted part (796 of 796 pass, 16 declared source conflicts, 2 declared gaps)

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
| PASS | X rail 1 WR | 28 | 28.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 HR | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D hole count | 13 | 13 | - | S209 p.209 |
| PASS | X rail 1 hole 1 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 D P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 D P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d hole count | 13 | 13 | - | S209 p.209 |
| PASS | X rail 1 hole 1 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 1 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 2 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 3 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 4 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 5 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 6 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 7 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 8 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 9 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 10 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 11 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 12 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 hole 13 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 1 d P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 1 d P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 WR | 28 | 28.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 HR | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D hole count | 13 | 13 | - | S209 p.209 |
| PASS | X rail 2 hole 1 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 D P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 D P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d hole count | 13 | 13 | - | S209 p.209 |
| PASS | X rail 2 hole 1 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 1 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 2 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 3 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 4 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 5 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 6 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 7 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 8 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 9 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 10 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 11 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 12 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 hole 13 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | X rail 2 d P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | X rail 2 d P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 WR | 28 | 28.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 HR | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D hole count | 13 | 13 | - | S209 p.209 |
| PASS | Y rail 1 hole 1 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 D centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 D P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 D P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d hole count | 13 | 13 | - | S209 p.209 |
| PASS | Y rail 1 hole 1 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 1 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 2 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 3 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 4 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 5 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 6 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 7 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 8 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 9 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 10 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 11 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 12 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 d centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 hole 13 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 1 d P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 1 d P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 length | 1000 | 1000.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 WR | 28 | 28.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 HR | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D hole count | 13 | 13 | - | S209 p.209 |
| PASS | Y rail 2 hole 1 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 D | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 D centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 h | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 h position | 26 | 26.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 D E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 D P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 D P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d hole count | 13 | 13 | - | S209 p.209 |
| PASS | Y rail 2 hole 1 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 1 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 2 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 3 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 4 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 5 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 6 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 7 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 8 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 9 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 10 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 11 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 12 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 d | 9 | 9.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 d centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 bore depth | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 hole 13 bore depth position | 14 | 14.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d E first | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 d E last | 20 | 20.0000 | +-0.005 | S209 p.209 |
| PASS | Y rail 2 d P 1 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 2 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 3 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 4 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 5 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 6 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 7 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 8 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 9 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 10 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 11 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | Y rail 2 d P 12 | 80 | 80.0000 | +-0.005 | S210 p.210 |
| PASS | assembly H rail pair 1 | 82 | 82.0000 | +-0.005 | S210 p.210 |
| PASS | assembly H rail pair 2 | 82 | 82.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 1 L along X | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 1 L along Y | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage rail centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 X carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 X carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage nipple seat | 380.3 | 380.3000 | +-0.005 | S210 p.210 |
| PASS | Block 1 X carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage rail centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 1 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 Y carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 1 Y carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage nipple seat | 380.3 | 380.3000 | +-0.005 | S210 p.210 |
| PASS | Block 1 Y carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 2 L along X | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 2 L along Y | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage rail centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 X carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 X carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage nipple seat | 522.3 | 522.3000 | +-0.005 | S210 p.210 |
| PASS | Block 2 X carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage rail centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 2 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 Y carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 2 Y carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage nipple seat | 380.3 | 380.3000 | +-0.005 | S210 p.210 |
| PASS | Block 2 Y carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 3 L along X | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 3 L along Y | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage rail centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 X carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 X carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage nipple seat | 380.3 | 380.3000 | +-0.005 | S210 p.210 |
| PASS | Block 3 X carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage rail centered | 429 | 429.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 3 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 Y carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 3 Y carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage nipple seat | 522.3 | 522.3000 | +-0.005 | S210 p.210 |
| PASS | Block 3 Y carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 closed body | yes | yes | - | S210 p.210 |
| PASS | Block 4 L along X | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 4 L along Y | 97.4 | 97.4000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage rail centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 X carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 X carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 X carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage nipple seat | 522.3 | 522.3000 | +-0.005 | S210 p.210 |
| PASS | Block 4 X carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage rail centered | 571 | 571.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage H1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage L1 | 70 | 70.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 1 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 M | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 l near | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage mounting hole 2 l far | 10 | 10.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage C4 | 61 | 61.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B | 40 | 40.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B1 left | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage B1 right | 15 | 15.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage N | 49 | 49.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage L2 | 58 | 58.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage C3 | 19.2 | 19.2000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K1 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage K1 1 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K1 2 | 5.25 | 5.2500 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K2 screw axes | 2 | 2 | - | S210 p.210 |
| PASS | Block 4 Y carriage K2 1 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage K2 2 | 6 | 6.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage H2 end port | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 Y carriage H3 side screw 1 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| CONFLICT | Block 4 Y carriage H3 side screw 2 from the other rail base | 31.2 | 50.8000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage G | 12 | 12.0000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage nipple seat | 522.3 | 522.3000 | +-0.005 | S210 p.210 |
| PASS | Block 4 Y carriage nipple height | 35.5 | 35.5000 | +-0.005 | S210 p.210 |
| PASS | unique body names | 16 | 16 | - | S203 p.203 |

## Pictures (ours only)

![proof-ag30c2r1000-r1000z0pii-section.png](shots/proof-ag30c2r1000-r1000z0pii-section.png)
![proof-ag30c2r1000-r1000z0pii-part.png](shots/proof-ag30c2r1000-r1000z0pii-part.png)
![proof-ag30c2r1000-r1000z0pii-block.png](shots/proof-ag30c2r1000-r1000z0pii-block.png)

`proof-ag30c2r1000-r1000z0pii-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
