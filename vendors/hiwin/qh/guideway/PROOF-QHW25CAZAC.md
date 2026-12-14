# Proof: QHW25CAZAC

Generator `hiwin.qh.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qh-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.104, end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QHW25CAZAC    # writes .proof/QHW25CAZAC/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): block 1 N; block 1 block_kg. Listed differences and gaps: 9.

## Outline against the drawing

Over 8241 points of the drawing's outline: max 0.972 mm to ours, 95 % within 0.633 mm, mean 0.1444 mm; ours to the drawing: max 2.989 mm. The drawing's line is 0.39 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 70 | - | 70 | +0.000 | 0.005 | match | Printed table value |
| H - H1 | 1 | 30.5 | - | 30.5 | +0.000 | 0.005 | match | Printed table value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1362.991 mm², Iu 94240.7 mm⁴, Iv 524456.3 mm⁴ (exact integrals over 32 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Overlay reference: size 25 catalog end view, rescaled to size 25. Other sizes have no separate end-view artwork on these pages; this comparison does not independently establish their undimensioned profile.
2. Drawing x/y scale ratio: 1.00001 (1 means one scale); half-stroke uncertainty 0.194 mm. Printed labels win; nothing is back-solved or tuned.
3. Rail and channel profiles, end cap drop and width, side step and flange body are drawn-only values measured from the p.103/p.104 vectors (data/drawn.csv, data/profiles.csv).
4. The end view also shows end cap screws, the grease nipple, seal lips and top surface recesses, which are not modeled and are excluded from block outline comparison. Rail paths, hidden lines and end-cap seams are also excluded; the exterior and channel boundary remain in the comparison.
5. The catalog draws the depth T step lower than the printed T; the model follows the printed value.
6. The catalog draws block corner chamfers but does not dimension them; the model has sharp corners; this accounts for the 0.97 mm maximum.
7. No block corner chamfer size or general chamfer standard was found in QH pp.94-106 or the general technical pages. Table 2-5-21 on p.102 limits fillets on mating mounting surfaces; it does not dimension the block corner chamfers.
8. Mass GAP: block .59 kg per block, printed p.104 (S104); the chapter states no density; no mass is compared.
9. N GAP: a standalone block has no rail side from which to measure N; the independent N measurement applies to assemblies only.

## The generator's spec check on the inserted part (20 of 20 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | closed bodies | 6 | 6 | - | S103 p.103 |
| PASS | bodies in the part | 6 | 6 | - | S103 p.103 |
| PASS | block 1 H | 36 | 36.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 H1 | 5.5 | 5.5000 | +-0.005 | S104 p.104 |
| GAP | block 1 N | 23.5 | - | - | S104 p.104 |
| PASS | block 1 W | 70 | 70.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 B | 57 | 57.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 B1 | 6.5 | 6.5000 | +-0.005 | S104 p.104 |
| PASS | block 1 C | 45 | 45.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 L1 | 58 | 58.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 L | 83.4 | 83.4000 | +-0.005 | S104 p.104 |
| PASS | block 1 K1 | 10.7 | 10.7000 | +-0.005 | S104 p.104 |
| PASS | block 1 K2 | 6 | 6.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 G | 12 | 12.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 nominal_hole | 8 | 8.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 T | 8 | 8.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 H2 | 6 | 6.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 H3 | 5 | 5.0000 | +-0.005 | S104 p.104 |
| GAP | block 1 block_kg | 0.59 | - | - | S104 p.104 |
| PASS | block 1 T1 | 14 | 14.0000 | +-0.005 | S104 p.104 |
| PASS | block 1 end_seal_t | 2.5 | 2.5000 | +-0.005 | S100 p.100 table 2-5-15 |
| PASS | block 1 mounting pattern centered along L1 | 0 | -0.0000 | +-0.005 | S104 p.104 |

## Pictures (ours only)

![proof-qhw25cazac-section.png](shots/proof-qhw25cazac-section.png)
![proof-qhw25cazac-part.png](shots/proof-qhw25cazac-part.png)
![proof-qhw25cazac-end.png](shots/proof-qhw25cazac-end.png)

`proof-qhw25cazac-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
