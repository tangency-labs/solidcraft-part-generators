# Proof: MGN7C1R100Z0C

Generator `hiwin.mg.rail-set` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/mg-set/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.88 table (1), end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof MGN7C1R100Z0C    # writes .proof/MGN7C1R100Z0C/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): Block 1 mass kg (volume mm3 shown); rail mass kg/m (volume mm3 shown). Listed differences and gaps: 5.

## Outline against the drawing

Over 12261 points of the drawing's outline: max 0.019 mm to ours, 95 % within 0.015 mm, mean 0.0036 mm, leaving out 52 listed place(s); ours to the drawing: max 0.575 mm. The drawing's line is 0.14 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 7 | - | 7 | +0.000 | 0.005 | match | Rail end face at x = 0 |
| HR | 1 | 4.8 | - | 4.8 | +0.000 | 0.005 | match | Rail end face at x = 0 |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 33.600 mm², Iu 64.5 mm⁴, Iv 137.2 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Rail strokes of the p.88 end view: horizontal scale from printed WR = 7 mm, vertical scale from printed HR = 4.8 mm; x/y scale ratio 0.946; half-stroke uncertainty 0.0724 mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.
2. One end view serves MGN7, MGN9 and MGN12, so it cannot be to scale for all three; MGN15 has its own.
3. GAP: envelope-only comparison. The catalog draws the rail raceway grooves, chamfers and the bottom end notch but does not dimension them, so they are not modeled; they account for the 0.58 to 1.08 mm ours-to-drawing (reverse) maximum across MGN7 to MGN15 (this page's figure is given above). Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty. These details remain visible; the unmasked and reverse distances still include them. No full-profile match is claimed.
4. The block is not in this section; its printed dimensions are spec rows.
5. GAP: HIWIN G99TE24-2410 printed p.88 table 2-4-19 (1) publishes 0.01 kg per MGN7C block and 0.22 kg/m for the rail. Plastic end caps, seals and steel raceways are omitted; no assembly density is established and no mass comparison is made. Checker volume is diagnostic only.

## The generator's spec check on the inserted part (114 of 114 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 6 | 6 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Rail length | 100 | 100.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail WR | 7 | 7.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail HR | 4.8 | 4.8000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L | 22.5 | 22.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 W | 17 | 17.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H-H1 | 6.5 | 6.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail start | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail left | -3.5 | -3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail base | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail bore diameter groups | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d diameter | 2.4 | 2.4000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D diameter | 4.2 | 4.2000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 2 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 3 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 4 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 5 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 6 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d hole count | 7 | 7 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d E start | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d E end | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d P 0 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 1 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 2 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 3 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 4 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 5 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d position 0 | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 1 | 20 | 20.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 2 | 35 | 35.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 3 | 50 | 50.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 4 | 65 | 65.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 5 | 80 | 80.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 6 | 95 | 95.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 2 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 3 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 4 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 5 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 6 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D hole count | 7 | 7 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail D E start | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D E end | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D P 0 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 1 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 2 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 3 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 4 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 5 | 15 | 15.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D position 0 | 5 | 5.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 1 | 20 | 20.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 2 | 35 | 35.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 3 | 50 | 50.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 4 | 65 | 65.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 5 | 80 | 80.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 6 | 95 | 95.0000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail counterbore floor count | 7 | 7 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 0 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 1 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 2 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 3 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 4 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 5 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 6 | 2.3 | 2.3000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H1 | 1.5 | 1.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L1 | 13.5 | 13.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start W | 17 | 17.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H1 | 1.5 | 1.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start length | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end W | 17 | 17.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H1 | 1.5 | 1.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end length | 4.5 | 4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B | 12 | 12.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 C | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting corner -1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner -1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 C margin start | 2.75 | 2.7500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 C margin end | 2.75 | 2.7500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 B1 left | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B1 right | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 N | 5 | 5.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 0 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 1 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 2 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 3 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 0 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 1 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 2 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 3 | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication start axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication end axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication axis count | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 Gn nominal 0 | 1.2 | 1.2000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 0 | 1.5 | 1.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 Gn nominal 1 | 1.2 | 1.2000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 1 | 1.5 | 1.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 1 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 L Max | 23.1 | 23.1000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3 |
| PASS | Block 1 seal lip start length | 0.3 | 0.3000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip start join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| PASS | Block 1 seal lip end length | 0.3 | 0.3000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip end join | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| GAP | Block 1 mass kg (volume mm3 shown) | 0.01 | 1148.4841 | - | S4 p.88 table 2-4-19 (1) |
| GAP | rail mass kg/m (volume mm3 shown) | 0.22 | 3057.7756 | - | S4 p.88 table 2-4-19 (1) |

## Pictures (ours only)

![proof-mgn7c1r100z0c-section.png](shots/proof-mgn7c1r100z0c-section.png)
![proof-mgn7c1r100z0c-part.png](shots/proof-mgn7c1r100z0c-part.png)
![proof-mgn7c1r100z0c-end.png](shots/proof-mgn7c1r100z0c-end.png)

`proof-mgn7c1r100z0c-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
