# Proof: WER27R1000P

Generator `hiwin.we.guideway` 0.1.1, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/we-rail/, the way a user gets it.

Source: HIWIN G99TE24-2410 (2024), printed p.73; visible rail portions in block end view; bearing interface occluded.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof WER27R1000P    # writes .proof/WER27R1000P/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance 7.836 mm from ours to source exceeds tolerance 0.294 mm. Declared gaps (shown, not counted as matching): rail kg/m; raceway outline. Listed differences and gaps: 6.

## Outline against the drawing

Ours to source: max 7.836 mm. Catalog lines not modeled: max 2.316 mm (source to ours; 33567 samples). Source to ours: 95 % within 2.216 mm, mean 0.9242 mm. The drawing's line is 0.29 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 42 | - | 42 | +0.000 | 0.005 | match | S1 printed p.73; label takes precedence over schematic artwork |
| HR | 1 | 15 | - | 15 | +0.000 | 0.005 | match | S1 printed p.73; label takes precedence over schematic artwork |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 630.000 mm², Iu 92610.0 mm⁴, Iv 11812.5 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Schematic end view: X/Y scale ratio 1.034188 between the two printed dimensions 42 and 15 mm; the overlay keeps the mean isotropic scale 1.409536 pt/mm. Half-stroke uncertainty +/-0.147212 mm.
2. No drawn-only dimension was back-solved. Printed labels win; scale distortion alone is not a source conflict.
3. DECLARED GAP: p.73 size 27 visible rail portions retain their own printed WR and HR calibration. The block occludes the bearing interface; block edges inside the clip are retained. This is not a complete rail section or evidence for sizes without their own view. Do not derive geometry from it.
4. DECLARED GAP: raceways, underside relief and rounds are not yet modeled. This overlay is diagnostic and establishes no drawing-match claim.
5. DECLARED GAP: printed rail mass 4.7 kg/m (S1 p.73); no cited material density, so no mass calculation or pass is supplied.
6. Hidden thread paths are excluded from the outer end-section comparison. Mounting holes have nominal cylindrical envelopes; thread helices are omitted.

## The generator's spec check on the inserted part (457 of 457 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed rail | 1 | 1 | - | S1 G99TE24-2410 printed p.73 |
| PASS | transverse minimum datum | -21 | -21.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | transverse maximum datum | 21 | 21.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | vertical minimum datum | 0 | 0.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | vertical maximum datum | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | WR | 42 | 42.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | rail length | 1000 | 1000.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | HR | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | vertical cylindrical walls | 68 | 68 | - | S1 G99TE24-2410 printed p.73 |
| PASS | other cylindrical walls | 0 | 0 | - | S1 G99TE24-2410 printed p.73 |
| PASS | counterbore floor measurements | 34 | 34 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 left longitudinal position | 20 | 20.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 1 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 right longitudinal position | 20 | 20.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 1 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 left longitudinal position | 80 | 80.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 2 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 right longitudinal position | 80 | 80.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 2 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 left longitudinal position | 140 | 140.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 3 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 right longitudinal position | 140 | 140.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 3 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 left longitudinal position | 200 | 200.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 4 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 right longitudinal position | 200 | 200.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 4 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 left longitudinal position | 260 | 260.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 5 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 right longitudinal position | 260 | 260.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 5 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 left longitudinal position | 320 | 320.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 6 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 right longitudinal position | 320 | 320.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 6 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 left longitudinal position | 380 | 380.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 7 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 right longitudinal position | 380 | 380.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 7 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 left longitudinal position | 440 | 440.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 8 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 right longitudinal position | 440 | 440.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 8 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 left longitudinal position | 500 | 500.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 9 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 right longitudinal position | 500 | 500.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 9 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 left longitudinal position | 560 | 560.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 10 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 right longitudinal position | 560 | 560.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 10 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 left longitudinal position | 620 | 620.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 11 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 right longitudinal position | 620 | 620.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 11 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 left longitudinal position | 680 | 680.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 12 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 right longitudinal position | 680 | 680.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 12 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 left longitudinal position | 740 | 740.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 13 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 right longitudinal position | 740 | 740.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 13 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 left longitudinal position | 800 | 800.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 14 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 right longitudinal position | 800 | 800.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 14 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 left longitudinal position | 860 | 860.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 15 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 right longitudinal position | 860 | 860.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 15 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 left longitudinal position | 920 | 920.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 16 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 right longitudinal position | 920 | 920.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 16 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 left coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 left d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 left D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 left transverse position | -12 | -12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 left longitudinal position | 980 | 980.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 17 left h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 right coaxial walls | 2 | 2 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 right d | 4.5 | 4.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 right D | 7.5 | 7.5000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 right transverse position | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 right longitudinal position | 980 | 980.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 17 right h | 5.3 | 5.3000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | unmatched cylindrical walls | 0 | 0 | - | S1 G99TE24-2410 printed p.73 |
| PASS | station 1 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 2 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 3 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 3 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 4 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 4 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 5 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 5 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 6 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 6 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 7 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 7 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 8 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 8 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 9 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 9 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 10 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 10 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 11 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 11 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 12 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 12 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 13 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 13 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 14 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 14 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 15 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 15 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 16 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 16 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | station 17 WB | 24 | 24.0000 | +-0.005 | S1 G99TE24-2410 printed p.73 |
| PASS | station 17 P | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | first E | 20 | 20.0000 | +-0.5 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| PASS | last E | 20 | 20.0000 | +-0.5 | S1 G99TE24-2410 printed p.72 Table 2-3-20 |
| GAP | rail kg/m | 4.7 | - | - | S1 G99TE24-2410 printed p.73 |
| GAP | raceway outline | - | - | - | S1 G99TE24-2410 printed p.73 |
| PASS | bolt cap count | 34 | 34 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 1 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 2 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 3 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 4 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 5 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 6 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 7 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 8 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 9 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 10 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 11 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 12 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 13 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 14 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 15 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 16 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 -1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: located body | 1 | 1 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: cap_D | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: cap_D longitudinal | 7.65 | 7.6500 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: cap_H | 1.1 | 1.1000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: top seating | 15 | 15.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | bolt cap 17 1: closed | True | True | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |
| PASS | unmatched bolt caps | 0 | 0 | - | S1 G99TE24-2410 printed p.69 Table 2-3-13 |

## Pictures (ours only)

![proof-wer27r1000p-section.png](shots/proof-wer27r1000p-section.png)
![proof-wer27r1000p-part.png](shots/proof-wer27r1000p-part.png)
![proof-wer27r1000p-end.png](shots/proof-wer27r1000p-end.png)

`proof-wer27r1000p-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
