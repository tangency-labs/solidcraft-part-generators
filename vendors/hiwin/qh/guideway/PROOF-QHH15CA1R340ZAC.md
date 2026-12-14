# Proof: QHH15CA1R340ZAC

Generator `hiwin.qh.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qh-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.103, end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QHH15CA1R340ZAC    # writes .proof/QHH15CA1R340ZAC/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): block 1 block_kg; rail rail_kg_m. Listed differences and gaps: 9.

## Outline against the drawing

Over 5628 points of the drawing's outline: max 0.190 mm to ours, 95 % within 0.178 mm, mean 0.1170 mm; ours to the drawing: max 0.182 mm. The drawing's line is 0.24 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 15 | - | 15 | +0.000 | 0.005 | match | Printed table value |
| HR | 1 | 15 | - | 15 | +0.000 | 0.005 | match | Printed table value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 193.313 mm², Iu 3811.1 mm⁴, Iv 2878.6 mm⁴ (exact integrals over 24 lines and 4 arcs of the end face).

## Differences and gaps (none hidden)

1. Overlay reference: size 25 catalog end view, rescaled to size 15. Other sizes have no separate end-view artwork on these pages; this comparison does not independently establish their undimensioned profile.
2. Drawing x/y scale ratio: 1.04548 (1 means one scale); half-stroke uncertainty 0.122 mm. Printed labels win; nothing is back-solved or tuned.
3. Rail and channel profiles, end cap drop and width, side step and flange body are drawn-only values measured from the p.103/p.104 vectors (data/drawn.csv, data/profiles.csv).
4. The end view also shows end cap screws, the grease nipple, seal lips and top surface recesses, which are not modeled and are excluded from block outline comparison. Rail paths, hidden lines and end-cap seams are also excluded; the exterior and channel boundary remain in the comparison.
5. The catalog draws the depth T step lower than the printed T; the model follows the printed value.
6. The size-25 rail reference is 23 by 22 mm. Its aspect ratio differs from size 20 (20 by 17.5 mm), giving a scale ratio near 0.915. The runtime uses the mean axis scale, so the overlay retains aspect-ratio error; it is not a separate size-20 drawing or independent profile validation.
7. Assembly overlay compares only the rail end at x = 0 with the rail paths of the p.103 end view; it does not compare the block.
8. Mass GAP: rail 1.45 kg/m, printed p.103 (S103); the chapter states no density; no mass is compared.
9. Mass GAP: block .18 kg per block, printed p.103 (S103); the chapter states no density; no mass is compared.

## The generator's spec check on the inserted part (31 of 31 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | closed bodies | 7 | 7 | - | S103 p.103 |
| PASS | bodies in the part | 7 | 7 | - | S103 p.103 |
| PASS | block 1 H | 28 | 28.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 H1 | 4 | 4.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 N | 9.5 | 9.5000 | +-0.005 | S103 p.103 |
| PASS | block 1 W | 34 | 34.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 B | 26 | 26.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 B1 | 4 | 4.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 C | 26 | 26.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 L1 | 39.4 | 39.4000 | +-0.005 | S103 p.103 |
| PASS | block 1 L | 61.4 | 61.4000 | +-0.005 | S103 p.103 |
| PASS | block 1 K1 | 10 | 10.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 K2 | 5 | 5.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 G | 5.3 | 5.3000 | +-0.005 | S103 p.103 |
| PASS | block 1 nominal_hole | 4 | 4.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 thread_depth | 5 | 5.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 T | 6 | 6.0000 | +-0.005 | S103 p.103 |
| PASS | block 1 H2 | 7.95 | 7.9500 | +-0.005 | S103 p.103 |
| PASS | block 1 H3 | 8.2 | 8.2000 | +-0.005 | S103 p.103 |
| GAP | block 1 block_kg | 0.18 | - | - | S103 p.103 |
| PASS | rail WR | 15 | 15.0000 | +-0.005 | S103 p.103 |
| PASS | rail HR | 15 | 15.0000 | +-0.005 | S103 p.103 |
| PASS | rail D | 7.5 | 7.5000 | +-0.005 | S103 p.103 |
| PASS | rail h | 5.3 | 5.3000 | +-0.005 | S103 p.103 |
| PASS | rail d | 4.5 | 4.5000 | +-0.005 | S103 p.103 |
| PASS | rail P | 60 | 60.0000 | +-0.005 | S103 p.103 |
| PASS | rail E | 20 | 20.0000 | +-0.005 | S103 p.103 |
| GAP | rail rail_kg_m | 1.45 | - | - | S103 p.103 |
| PASS | block 1 end_seal_t | 3 | 3.0000 | +-0.005 | S100 p.100 table 2-5-15 |
| PASS | block 1 mounting pattern centered along L1 | 0 | -0.0000 | +-0.005 | S103 p.103 |
| PASS | rail ordered length | 340 | 340.0000 | +-0.005 | S94 p.94 ordering length; S95 p.95 table 2-5-3 range |
| PASS | rail mounting holes | 6 | 6 | - | S103 p.103; L = 2E + (n-1)P |
| PASS | blocks within the rail and apart | yes | yes | - | S94 p.94 |

## Pictures (ours only)

![proof-qhh15ca1r340zac-section.png](shots/proof-qhh15ca1r340zac-section.png)
![proof-qhh15ca1r340zac-part.png](shots/proof-qhh15ca1r340zac-part.png)
![proof-qhh15ca1r340zac-end.png](shots/proof-qhh15ca1r340zac-end.png)

`proof-qhh15ca1r340zac-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
