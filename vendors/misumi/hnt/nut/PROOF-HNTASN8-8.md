# Proof: HNTASN8-8

Generator `misumi.hnt.nut` 0.3.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hntasn8-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2799.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HNTASN8-8    # writes .proof/HNTASN8-8/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): side outline (volume shown, not an outline measurement). Listed differences and gaps: 5.

## Outline against the drawing

Over 4020 points of the drawing's outline: max 0.608 mm to ours, 95 % within 0.607 mm, mean 0.2535 mm; ours to the drawing: max 0.628 mm. The drawing's line is 0.23 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| width | 1 | 14.5 | - | 14.5 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |
| thickness | 1 | 6 | - | 6 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 68.438 mm², Iu 179.6 mm⁴, Iv 806.9 mm⁴ (exact integrals over 10 lines and 8 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. The page draws one HNTA side view for every HNTA type, scaled to the HNTA8 thickness T = 6.5; HNTASN8 prints T = 6.0. The printed T wins, so the thickness of the drawing and of this part differ by 0.5 mm by construction.
3. The side artwork is not drawn to one scale: scaled to the printed width, its x/y scale ratio is 0.96 (1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.
4. Flanks and rounds are the HNTA8 drawn-only values (data/hnta-outline.csv, read once), with the one HNTA8 tip back-solve (measured 0.296566, used 0.19 within uncertainty 0.118109). Nothing else adjusted.
5. Nominal cylindrical thread hole only. Helices, lead-in and coating thickness not modelled. Needs review.

## The generator's spec check on the inserted part (9 of 9 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S4 2019 US p.2799 |
| PASS | length | 20 | 20.0000 | +-0.005 | S4 2019 US p.2799 |
| PASS | width | 14.5 | 14.5000 | +-0.005 | S4 2019 US p.2799 |
| PASS | thickness | 6 | 6.0000 | +-0.005 | S4 2019 US p.2799 |
| PASS | neck | 9.8 | 9.8000 | +-0.005 | S4 2019 US p.2799 |
| PASS | shoulder | 4.5 | 4.5000 | +-0.005 | S4 2019 US p.2799 |
| PASS | nominal thread hole M8 | 8 | 8.0000 | +-0.005 | S4 2019 US p.2799 |
| PASS | hole centre 0 | 10 | 10.0000 | +-0.005 | S4 2019 US p.2799; centred in drawing |
| PASS | hole centre 1 | 0 | 0.0000 | +-0.005 | S4 2019 US p.2799; centred in drawing |
| GAP | side outline (volume shown, not an outline measurement) | 0 | 1067.1744 | - | S4 2019 US p.2799 |

## Pictures (ours only)

![proof-hntasn8-8-section.png](shots/proof-hntasn8-8-section.png)
![proof-hntasn8-8-part.png](shots/proof-hntasn8-8-part.png)
![proof-hntasn8-8-side.png](shots/proof-hntasn8-8-side.png)

`proof-hntasn8-8-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
