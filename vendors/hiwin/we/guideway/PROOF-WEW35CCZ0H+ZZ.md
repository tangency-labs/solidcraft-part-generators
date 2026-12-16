# Proof: WEW35CCZ0H+ZZ

Generator `hiwin.we.guideway` 0.1.1, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/we-carriage/, the way a user gets it.

Source: HIWIN G99TE24-2410 (2024), printed p.74; schematic end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof WEW35CCZ0H+ZZ    # writes .proof/WEW35CCZ0H+ZZ/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the WEW27 drawing for WEW35; the overlay is not to scale for this size (printed p.74). Declared gaps (shown, not counted as matching): block kg; L maximum; bottom seals; sculpted outline and lower body width. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 21.733 mm. Catalog lines not modeled: max 14.249 mm (source to ours; 113967 samples). Source to ours: 95 % within 12.085 mm, mean 5.0489 mm. HIWIN prints the WEW27 drawing for WEW35; the overlay is not to scale for this size (printed p.74).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 120 | - | 120 | +0.000 | 0.005 | match | S1 printed p.74; label takes precedence over schematic artwork |
| H | 1 | 35 | - | 35 | +0.000 | 0.005 | match | S1 printed p.74; label takes precedence over schematic artwork |
| H1 | 1 | 4 | - | 4 | -0.000 | 0.005 | match | S1 printed p.74; label takes precedence over schematic artwork |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 2306.968 mm², Iu 2924377.4 mm⁴, Iv 133522.9 mm⁴ (exact integrals over 16 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Schematic end view: X/Y scale ratio 0.999955 between the two printed dimensions 80 and 27 mm; the overlay keeps the mean isotropic scale 1.418694 pt/mm. Half-stroke uncertainty +/-0.146261 mm.
2. No drawn-only dimension was back-solved. Printed labels win; scale distortion alone is not a source conflict.
3. DECLARED GAP: the catalog prints no end view of this size; the size 27 artwork retains its own printed W and H calibration. It is not evidence for the requested size; differences are expected.
4. Rail lines below the block underside are removed: the compared section is the block alone.
5. DECLARED GAP: the sculpted outline, raceway profile and rounds are not modeled. This overlay is diagnostic and establishes no drawing-match claim.
6. DECLARED GAP: printed block mass 1.26 kg; no cited material density, so no mass calculation or pass is supplied.
7. Flange lower body and end cap width follow the square block of the same size (approximate); the p.74 views of sizes 17 and 27 measure 49.4 and 61.4 mm against 50 and 62 mm.

## The generator's spec check on the inserted part (78 of 78 pass, 4 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | bolt cap body count | 0 | 0 | - | S1 G99TE24-2410 printed p.62 |
| PASS | scraper body count | 2 | 2 | - | S1 G99TE24-2410 printed p.62 |
| PASS | total body count | 8 | 8 | - | S1 G99TE24-2410 printed p.62 |
| PASS | all bodies closed | 1 | 1 | - | S1 G99TE24-2410 printed p.62 |
| PASS | rail body count | 0 | 0 | - | S1 G99TE24-2410 printed p.62 |
| PASS | block body count | 1 | 1 | - | S1 G99TE24-2410 printed p.62 |
| PASS | cap body count | 2 | 2 | - | S1 G99TE24-2410 printed p.62 |
| PASS | seal body count | 2 | 2 | - | S1 G99TE24-2410 printed p.62 |
| PASS | nipple body count | 1 | 1 | - | S1 G99TE24-2410 printed p.62 |
| PASS | front seal_t1 | 2 | 2.0000 | +-0.005 | S1 G99TE24-2410 printed p.68 Table 2-3-11 |
| PASS | front seal seating | 0 | 0.0000 | +-0.005 | S1 G99TE24-2410 printed p.68 Table 2-3-11 |
| PASS | front scraper_t2 | 1.5 | 1.5000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-12 |
| PASS | front scraper seating | 0 | 0.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-12 |
| PASS | back seal_t1 | 2 | 2.0000 | +-0.005 | S1 G99TE24-2410 printed p.68 Table 2-3-11 |
| PASS | back seal seating | 0 | -0.0000 | +-0.005 | S1 G99TE24-2410 printed p.68 Table 2-3-11 |
| PASS | back scraper_t2 | 1.5 | 1.5000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-12 |
| PASS | back scraper seating | 0 | 0.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 Table 2-3-12 |
| PASS | H | 35 | 35.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | H1 | 4 | 4.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | W | 120 | 120.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | L1 | 77.6 | 77.6000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | L | 105.6 | 105.6000 | +-0.005 | S1 G99TE24-2410 printed p.69 |
| PASS | front cap seated on steel body | 0 | 0.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front end extension (L-L1)/2 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 |
| PASS | back cap seated on steel body | 0 | -0.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back end extension (L-L1)/2 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.69 |
| PASS | N left | 25.5 | 25.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | N right | 25.5 | 25.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | channel width (WR) | 69 | 69.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | channel ceiling (HR) | 19 | 19.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | T left | 11.2 | 11.2000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | T right | 11.2 | 11.2000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | other steel body cylindrical walls | 0 | 0 | - | S1 G99TE24-2410 printed p.74 |
| PASS | mounting hole count | 6 | 6 | - | S1 G99TE24-2410 printed p.74 |
| PASS | front left hole transverse position | -53.5 | -53.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front left hole longitudinal position | -30 | -30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front left hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front left hole internal floor count | 0 | 0 | - | S1 G99TE24-2410 printed p.74 |
| PASS | front left hole through thread T1 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front center hole transverse position | 0 | -0.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front center hole longitudinal position | -30 | -30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front center hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front center hole internal floor count | 2 | 2 | - | S1 G99TE24-2410 printed p.74 |
| PASS | front right hole transverse position | 53.5 | 53.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front right hole longitudinal position | -30 | -30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front right hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front right hole internal floor count | 0 | 0 | - | S1 G99TE24-2410 printed p.74 |
| PASS | front right hole through thread T1 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back left hole transverse position | -53.5 | -53.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back left hole longitudinal position | 30 | 30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back left hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back left hole internal floor count | 0 | 0 | - | S1 G99TE24-2410 printed p.74 |
| PASS | back left hole through thread T1 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back center hole transverse position | 0 | -0.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back center hole longitudinal position | 30 | 30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back center hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back center hole internal floor count | 2 | 2 | - | S1 G99TE24-2410 printed p.74 |
| PASS | back right hole transverse position | 53.5 | 53.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back right hole longitudinal position | 30 | 30.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back right hole M | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back right hole internal floor count | 0 | 0 | - | S1 G99TE24-2410 printed p.74 |
| PASS | back right hole through thread T1 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | B | 107 | 107.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | B1 left | 6.5 | 6.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | B1 right | 6.5 | 6.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | C | 60 | 60.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | T1 left | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | T1 right | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | T1 | 14 | 14.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front K1 | 13.35 | 13.3500 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front K2 | 5.25 | 5.2500 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | front H3 | 6.5 | 6.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back K1 | 13.35 | 13.3500 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back K2 | 5.25 | 5.2500 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | back H3 | 6.5 | 6.5000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | G | 12 | 12.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | grease nipple seated on the cap | 0 | -0.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| PASS | H2 | 8 | 8.0000 | +-0.005 | S1 G99TE24-2410 printed p.74 |
| GAP | block kg | 1.26 | - | - | S1 G99TE24-2410 printed p.74 |
| GAP | L maximum | 111.6 | - | - | S1 G99TE24-2410 printed p.69 |
| GAP | bottom seals | - | - | - | S1 G99TE24-2410 printed p.68 |
| GAP | sculpted outline and lower body width | - | - | - | S1 G99TE24-2410 printed p.74 |

## Pictures (ours only)

![proof-wew35ccz0h-zz-section.png](shots/proof-wew35ccz0h-zz-section.png)
![proof-wew35ccz0h-zz-part.png](shots/proof-wew35ccz0h-zz-part.png)
![proof-wew35ccz0h-zz-end.png](shots/proof-wew35ccz0h-zz-end.png)

`proof-wew35ccz0h-zz-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
