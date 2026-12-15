# Proof: HNTU6-6

Generator `misumi.hnt.nut` 0.4.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hntu-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2757.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HNTU6-6    # writes .proof/HNTU6-6/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): side outline (volume shown, not an outline measurement). Listed differences and gaps: 6.

## Outline against the drawing

Over 4020 points of the drawing's outline: max 1.460 mm to ours, 95 % within 1.197 mm, mean 0.6874 mm; ours to the drawing: max 1.588 mm. The drawing's line is 0.16 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| width | 1 | 15 | - | 15 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |
| thickness | 1 | 6.8 | - | 6.8 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 79.784 mm², Iu 260.1 mm⁴, Iv 1059.1 mm⁴ (exact integrals over 10 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. No printed mass or density; no independent numerical mass check.
2. Drawn-only flank endpoints have two printed axis scales and half-stroke uncertainty in data/hntu-outline.csv. No back-solve.
3. Side artwork x/y scale ratio: 1.450; printed labels win. Outline is a diagnostic GAP.
4. Small drawn shoulder detents, ball, spring and internal recess are not modeled. Their dimensions are not printed; no mechanism or retention guarantee.
5. SHNTU8 material CONFLICT: ordering table says 316 stainless steel (sintering), material table and heading say 304. Neither grade is guaranteed.
6. Section x=0 is the extrusion end face. Nominal cylindrical thread only. CI validation pending.

## The generator's spec check on the inserted part (9 of 9 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S5 2019 US p.2757 |
| PASS | length | 16 | 16.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | width | 15 | 15.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | thickness | 6.8 | 6.8000 | +-0.005 | S5 2019 US p.2757 |
| PASS | neck | 7.8 | 7.8000 | +-0.005 | S5 2019 US p.2757 |
| PASS | shoulder | 6 | 6.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | nominal thread hole M6 | 6 | 6.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | hole center 0 | 5 | 5.0000 | +-0.005 | S5 2019 US p.2757; centered in drawing |
| PASS | hole center 1 | 0 | 0.0000 | +-0.005 | S5 2019 US p.2757; centered in drawing |
| GAP | side outline (volume shown, not an outline measurement) | 0 | 1084.2776 | - | S5 2019 US p.2757 |

## Pictures (ours only)

![proof-hntu6-6-section.png](shots/proof-hntu6-6-section.png)
![proof-hntu6-6-part.png](shots/proof-hntu6-6-part.png)
![proof-hntu6-6-side.png](shots/proof-hntu6-6-side.png)

`proof-hntu6-6-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
