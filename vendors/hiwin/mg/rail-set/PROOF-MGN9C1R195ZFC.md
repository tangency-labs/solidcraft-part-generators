# Proof: MGN9C1R195ZFC

Generator `hiwin.mg.rail-set` 0.1.7, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/mg-set/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.88 table (1), end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof MGN9C1R195ZFC    # writes .proof/MGN9C1R195ZFC/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.756 mm from ours to source exceeds tolerance 0.191 mm. Declared gaps (shown, not counted as matching): Block 1 mass kg (volume mm3 shown); rail mass kg/m (volume mm3 shown). Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.756 mm. Catalog lines not modeled: max 0.024 mm (source to ours; 12261 samples). Leaving out 52 listed places; including them: 1.194 mm. Source to ours: 95 % within 0.020 mm, mean 0.0047 mm. The drawing's line is 0.19 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 9 | - | 9 | +0.000 | 0.005 | match | Rail end face at x = 0 |
| HR | 1 | 6.5 | - | 6.5 | +0.000 | 0.005 | match | Rail end face at x = 0 |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 58.500 mm², Iu 206.0 mm⁴, Iv 394.9 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Rail strokes of the p.88 end view: horizontal scale from printed WR = 9 mm, vertical scale from printed HR = 6.5 mm; x/y scale ratio 0.996; half-stroke uncertainty 0.0955 mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.
2. One end view serves MGN7, MGN9 and MGN12, so it cannot be to scale for all three; MGN15 has its own.
3. GAP: envelope-only comparison. The catalog draws the rail raceway grooves, chamfers and the bottom end notch but does not dimension them, so they are not modeled; they account for the 0.58 to 1.08 mm ours-to-drawing (reverse) maximum across MGN7 to MGN15 (this page's figure is given above). Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty. These details remain visible; the unmasked and reverse distances still include them. No full-profile match is claimed.
4. The block is not in this section; its printed dimensions are spec rows.
5. GAP: HIWIN G99TE24-2410 printed p.88 table 2-4-19 (1) publishes 0.016 kg per MGN9C block and 0.38 kg/m for the rail. Plastic end caps, seals and steel raceways are omitted; no assembly density is established and no mass comparison is made. Checker volume is diagnostic only.

## The generator's spec check on the inserted part (135 of 135 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 6 | 6 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Rail length | 195 | 195.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail WR | 9 | 9.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Rail HR | 6.5 | 6.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L | 28.9 | 28.9000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 W | 20 | 20.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H-H1 | 8 | 8.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail start | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail left | -4.5 | -4.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail base | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail bore diameter groups | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d diameter | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D diameter | 6 | 6.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 2 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 3 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 4 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 5 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 6 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 7 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 8 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d transverse center 9 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail d hole count | 10 | 10 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail d E start | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d E end | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d P 0 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 1 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 2 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 3 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 4 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 5 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 6 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 7 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d P 8 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail d position 0 | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 1 | 27.5 | 27.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 2 | 47.5 | 47.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 3 | 67.5 | 67.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 4 | 87.5 | 87.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 5 | 107.5 | 107.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 6 | 127.5 | 127.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 7 | 147.5 | 147.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 8 | 167.5 | 167.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail d position 9 | 187.5 | 187.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 1 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 2 | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 3 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 4 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 5 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 6 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 7 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 8 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D transverse center 9 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail D hole count | 10 | 10 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail D E start | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D E end | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D P 0 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 1 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 2 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 3 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 4 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 5 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 6 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 7 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D P 8 | 20 | 20.0000 | +-0.005 | S4 p.85 table 2-4-15 |
| PASS | rail D position 0 | 7.5 | 7.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 1 | 27.5 | 27.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 2 | 47.5 | 47.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 3 | 67.5 | 67.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 4 | 87.5 | 87.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 5 | 107.5 | 107.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 6 | 127.5 | 127.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 7 | 147.5 | 147.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 8 | 167.5 | 167.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail D position 9 | 187.5 | 187.5000 | +-0.005 | S4 p.85 Eq.2.4 |
| PASS | rail counterbore floor count | 10 | 10 | - | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 0 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 1 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 2 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 3 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 4 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 5 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 6 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 7 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 8 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | rail h 9 | 3.5 | 3.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H | 10 | 10.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H1 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 L1 | 18.9 | 18.9000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start W | 20 | 20.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H | 10 | 10.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start H1 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start length | 5 | 5.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end start join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end W | 20 | 20.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H | 10 | 10.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end H1 | 2 | 2.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end length | 5 | 5.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 end end join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B | 15 | 15.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 C | 10 | 10.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 mounting corner -1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner -1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,-1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 mounting corner 1,1 | 1 | 1 | - | S4 p.88 table 2-4-19 (1); symmetric B/C pattern in top view |
| PASS | Block 1 C margin start | 4.45 | 4.4500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 C margin end | 4.45 | 4.4500 | +-0.005 | S4 p.88 table 2-4-19 (1); symmetric C pattern in top view |
| PASS | Block 1 B1 left | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 B1 right | 2.5 | 2.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 N | 5.5 | 5.5000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 0 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 2 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M nominal 3 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 0 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 1 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 2 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 M depth 3 | 3 | 3.0000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication start axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication end axis count | 1 | 1 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication axis count | 2 | 2 | - | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 Gn nominal 0 | 1.4 | 1.4000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 0 | 1.8 | 1.8000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 0 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 Gn nominal 1 | 1.4 | 1.4000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 H2 1 | 1.8 | 1.8000 | +-0.005 | S4 p.88 table 2-4-19 (1) |
| PASS | Block 1 lubrication transverse center 1 | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1); end-view centerline |
| PASS | Block 1 L Max | 29.9 | 29.9000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3 |
| PASS | Block 1 seal lip start length | 0.5 | 0.5000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip start join | 0 | 0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| PASS | Block 1 seal lip end length | 0.5 | 0.5000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; derived equal split of L Max - L |
| PASS | Block 1 seal lip end join | 0 | -0.0000 | +-0.005 | S4 p.88 table 2-4-19 (1), note 3; lip adjoining the L envelope |
| GAP | Block 1 mass kg (volume mm3 shown) | 0.016 | 2173.7270 | - | S4 p.88 table 2-4-19 (1) |
| GAP | rail mass kg/m (volume mm3 shown) | 0.38 | 10129.2645 | - | S4 p.88 table 2-4-19 (1) |

## Pictures (ours only)

![proof-mgn9c1r195zfc-section.png](shots/proof-mgn9c1r195zfc-section.png)
![proof-mgn9c1r195zfc-part.png](shots/proof-mgn9c1r195zfc-part.png)
![proof-mgn9c1r195zfc-end.png](shots/proof-mgn9c1r195zfc-end.png)

`proof-mgn9c1r195zfc-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
