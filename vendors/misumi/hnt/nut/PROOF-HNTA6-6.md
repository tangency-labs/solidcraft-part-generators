# Proof: HNTA6-6

Generator `misumi.hnt.nut` 0.2.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hnta-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2759.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HNTA6-6    # writes .proof/HNTA6-6/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): side outline (volume shown, not an outline measurement). Listed differences and gaps: 5.

## Outline against the drawing

Over 4020 points of the drawing's outline: max 0.811 mm to ours, 95 % within 0.802 mm, mean 0.4973 mm; ours to the drawing: max 0.764 mm. The drawing's line is 0.27 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| width | 1 | 11.5 | - | 11.5 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |
| thickness | 1 | 6.3 | - | 6.3 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 57.876 mm², Iu 172.2 mm⁴, Iv 441.0 mm⁴ (exact integrals over 10 lines and 8 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. Printed shoulder and neck dimensions win over reused schematic artwork. Side outline comparison is diagnostic, not a match claim.
3. The side artwork is not drawn to one scale: scaled to the printed width, its x/y scale ratio is 0.78 (1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.
4. Flanks and rounds measured using two printed scales; half-stroke uncertainty in data/hnta-outline.csv. One HNTA8 tip back-solve: measured 0.296566, used 0.19 within uncertainty 0.118109, to fit adjacent rounds.
5. Nominal cylindrical thread hole only. Helices, lead-in and coating thickness not modelled. Both rows need review.

## The generator's spec check on the inserted part (9 of 9 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S3 2019 US p.2759 |
| PASS | length | 17 | 17.0000 | +-0.005 | S3 2019 US p.2759 |
| PASS | width | 11.5 | 11.5000 | +-0.005 | S3 2019 US p.2759 |
| PASS | thickness | 6.3 | 6.3000 | +-0.005 | S3 2019 US p.2759 |
| PASS | neck | 7.8 | 7.8000 | +-0.005 | S3 2019 US p.2759 |
| PASS | shoulder | 5.5 | 5.5000 | +-0.005 | S3 2019 US p.2759 |
| PASS | nominal thread hole M6 | 6 | 6.0000 | +-0.005 | S3 2019 US p.2759 |
| PASS | hole centre 0 | 8.5 | 8.5000 | +-0.005 | S3 2019 US p.2759; centred in drawing |
| PASS | hole centre 1 | 0 | 0.0000 | +-0.005 | S3 2019 US p.2759; centred in drawing |
| GAP | side outline (volume shown, not an outline measurement) | 0 | 805.7658 | - | S3 2019 US p.2759 |

## Pictures (ours only)

![proof-hnta6-6-section.png](shots/proof-hnta6-6-section.png)
![proof-hnta6-6-part.png](shots/proof-hnta6-6-part.png)
![proof-hnta6-6-side.png](shots/proof-hnta6-6-side.png)

`proof-hnta6-6-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
