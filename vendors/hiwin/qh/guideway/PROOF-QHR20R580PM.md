# Proof: QHR20R580PM

Generator `hiwin.qh.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qh-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.103, end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QHR20R580PM    # writes .proof/QHR20R580PM/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): rail rail_kg_m. Listed differences and gaps: 5.

## Outline against the drawing

Over 5628 points of the drawing's outline: max 0.459 mm to ours, 95 % within 0.445 mm, mean 0.2891 mm; ours to the drawing: max 0.495 mm. The drawing's line is 0.30 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 20 | - | 20 | +0.000 | 0.005 | match | Printed table value |
| HR | 1 | 17.5 | - | 17.5 | +0.000 | 0.005 | match | Printed table value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 300.708 mm², Iu 8069.2 mm⁴, Iv 7959.7 mm⁴ (exact integrals over 24 lines and 4 arcs of the end face).

## Differences and gaps (none hidden)

1. Overlay reference: size 25 catalog end view, rescaled to size 20. Other sizes have no separate end-view artwork on these pages; this comparison does not independently establish their undimensioned profile.
2. Drawing x/y scale ratio: 0.91479 (1 means one scale); half-stroke uncertainty 0.152 mm. Printed labels win; nothing is back-solved or tuned.
3. Rail and channel profiles, end cap drop and width, side step and flange body are drawn-only values measured from the p.103/p.104 vectors (data/drawn.csv, data/profiles.csv).
4. The size-25 rail reference is 23 by 22 mm. Its aspect ratio differs from size 20 (20 by 17.5 mm), giving a scale ratio near 0.915. The runtime uses the mean axis scale, so the overlay retains aspect-ratio error; it is not a separate size-20 drawing or independent profile validation.
5. Mass GAP: rail 2.21 kg/m, printed p.103 (S103); the chapter states no density; no mass is compared.

## The generator's spec check on the inserted part (11 of 11 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | closed bodies | 1 | 1 | - | S103 p.103 |
| PASS | bodies in the part | 1 | 1 | - | S103 p.103 |
| PASS | rail WR | 20 | 20.0000 | +-0.005 | S103 p.103 |
| PASS | rail HR | 17.5 | 17.5000 | +-0.005 | S103 p.103 |
| PASS | rail D | 9.5 | 9.5000 | +-0.005 | S103 p.103 |
| PASS | rail h | 8.5 | 8.5000 | +-0.005 | S103 p.103 |
| PASS | rail d | 6 | 6.0000 | +-0.005 | S103 p.103 |
| PASS | rail P | 60 | 60.0000 | +-0.005 | S103 p.103 |
| PASS | rail E | 20 | 20.0000 | +-0.005 | S103 p.103 |
| GAP | rail rail_kg_m | 2.21 | - | - | S103 p.103 |
| PASS | rail ordered length | 580 | 580.0000 | +-0.005 | S94 p.94 ordering length; S95 p.95 table 2-5-3 range |
| PASS | rail mounting holes | 10 | 10 | - | S103 p.103; L = 2E + (n-1)P |

## Pictures (ours only)

![proof-qhr20r580pm-section.png](shots/proof-qhr20r580pm-section.png)
![proof-qhr20r580pm-part.png](shots/proof-qhr20r580pm-part.png)
![proof-qhr20r580pm-end.png](shots/proof-qhr20r580pm-end.png)

`proof-qhr20r580pm-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
