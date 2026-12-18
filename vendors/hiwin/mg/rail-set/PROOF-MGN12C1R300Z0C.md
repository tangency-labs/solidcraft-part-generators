# Proof: MGN12C1R300Z0C

Generator `hiwin.mg.rail-set` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/mg-set/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.88 table (1), end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof MGN12C1R300Z0C    # writes .proof/MGN12C1R300Z0C/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): Block 1 mass kg (volume mm3 shown); rail mass kg/m (volume mm3 shown). Listed differences and gaps: 5.

## Outline against the drawing

Over 12261 points of the drawing's outline: max 0.032 mm to ours, 95 % within 0.025 mm, mean 0.0061 mm, leaving out 52 listed place(s); ours to the drawing: max 0.975 mm. The drawing's line is 0.24 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 12 | - | 12 | +0.000 | 0.005 | match | Rail end face at x = 0 |
| HR | 1 | 8 | - | 8 | +0.000 | 0.005 | match | Rail end face at x = 0 |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 96.000 mm², Iu 512.0 mm⁴, Iv 1152.0 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Rail strokes of the p.88 end view: horizontal scale from printed WR = 12 mm, vertical scale from printed HR = 8 mm; x/y scale ratio 0.919; half-stroke uncertainty 0.1222 mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.
2. One end view serves MGN7, MGN9 and MGN12, so it cannot be to scale for all three; MGN15 has its own.
3. GAP: envelope-only comparison. The catalog draws the rail raceway grooves, chamfers and the bottom end notch but does not dimension them, so they are not modeled; they account for the 0.58 to 1.08 mm ours-to-drawing (reverse) maximum across MGN7 to MGN15 (this page's figure is given above). Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty. These details remain visible; the unmasked and reverse distances still include them. No full-profile match is claimed.
4. The block is not in this section; its printed dimensions are spec rows.
5. GAP: HIWIN G99TE24-2410 printed p.88 table 2-4-19 (1) publishes 0.034 kg per MGN12C block and 0.65 kg/m for the rail. Plastic end caps, seals and steel raceways are omitted; no assembly density is established and no mass comparison is made. Checker volume is diagnostic only.

## The generator's spec check on the inserted part (149 of 149 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 6 | 6 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Rail length | 300 | 300.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail WR | 12 | 12.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail HR | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L | 34.7 | 34.7000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 W | 27 | 27.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H-H1 | 10 | 10.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail start | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail left | -6 | -6.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail base | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail bore diameter groups | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d diameter | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D diameter | 6 | 6.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 0 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 2 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 3 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 4 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 5 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 6 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 7 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 8 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 9 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 10 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 11 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d hole count | 12 | 12 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d E start | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d E end | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d P 0 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 1 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 2 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 3 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 4 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 5 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 6 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 7 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 8 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 9 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 10 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d position 0 | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 1 | 37.5 | 37.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 2 | 62.5 | 62.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 3 | 87.5 | 87.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 4 | 112.5 | 112.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 5 | 137.5 | 137.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 6 | 162.5 | 162.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 7 | 187.5 | 187.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 8 | 212.5 | 212.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 9 | 237.5 | 237.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 10 | 262.5 | 262.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 11 | 287.5 | 287.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D transverse center 0 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 2 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 3 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 4 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 5 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 6 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 7 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 8 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 9 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 10 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 11 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D hole count | 12 | 12 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail D E start | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D E end | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D P 0 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 1 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 2 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 3 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 4 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 5 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 6 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 7 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 8 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 9 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 10 | 25 | 25.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D position 0 | 12.5 | 12.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 1 | 37.5 | 37.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 2 | 62.5 | 62.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 3 | 87.5 | 87.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 4 | 112.5 | 112.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 5 | 137.5 | 137.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 6 | 162.5 | 162.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 7 | 187.5 | 187.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 8 | 212.5 | 212.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 9 | 237.5 | 237.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 10 | 262.5 | 262.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 11 | 287.5 | 287.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail counterbore floor count | 12 | 12 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 0 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 1 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 2 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 3 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 4 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 5 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 6 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 7 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 8 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 9 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 10 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 11 | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H | 13 | 13.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L1 | 21.7 | 21.7000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start W | 27 | 27.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H | 13 | 13.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start length | 6.5 | 6.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end W | 27 | 27.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H | 13 | 13.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end length | 6.5 | 6.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B | 20 | 20.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 C | 15 | 15.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting corner -1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner -1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 C margin start | 3.35 | 3.3500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 C margin end | 3.35 | 3.3500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 B1 left | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B1 right | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 N | 7.5 | 7.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 0 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 2 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 3 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 0 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 1 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 2 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 3 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication start axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication end axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication axis count | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 Gn nominal 0 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 0 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 0 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 Gn nominal 1 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 1 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 L Max | 35.1 | 35.1000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3 |
| PASS | Block 1 seal lip start length | 0.2 | 0.2000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip start join | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| PASS | Block 1 seal lip end length | 0.2 | 0.2000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip end join | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| GAP | Block 1 mass kg (volume mm3 shown) | 0.034 | 4458.0398 | - | S4 p.88 table 2-4-19 (1) |
| GAP | rail mass kg/m (volume mm3 shown) | 0.65 | 26869.0986 | - | S4 p.88 table 2-4-19 (1) |

## Pictures (ours only)

![proof-mgn12c1r300z0c-section.png](shots/proof-mgn12c1r300z0c-section.png)
![proof-mgn12c1r300z0c-part.png](shots/proof-mgn12c1r300z0c-part.png)
![proof-mgn12c1r300z0c-end.png](shots/proof-mgn12c1r300z0c-end.png)

`proof-mgn12c1r300z0c-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
