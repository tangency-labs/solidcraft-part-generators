# Proof: SHNTU8-8

Generator `misumi.hnt.nut` 0.4.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/shntu8-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2797.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SHNTU8-8    # writes .proof/SHNTU8-8/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): side outline (volume shown, not an outline measurement). Listed differences and gaps: 6.

## Outline against the drawing

Over 4020 points of the drawing's outline: max 2.633 mm to ours, 95 % within 2.250 mm, mean 1.0515 mm; ours to the drawing: max 2.109 mm. The drawing's line is 0.20 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| width | 1 | 17 | - | 17 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |
| thickness | 1 | 9 | - | 9 | +0.000 | 0.005 | match | Printed label; schematic side artwork conflicts |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 111.415 mm², Iu 635.7 mm⁴, Iv 1641.1 mm⁴ (exact integrals over 10 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. No printed mass or density; no independent numerical mass check.
2. Drawn-only flank endpoints have two printed axis scales and half-stroke uncertainty in data/hntu-outline.csv. No back-solve.
3. Side artwork x/y scale ratio: 1.241; printed labels win. Outline is a diagnostic GAP.
4. Small drawn shoulder detents, ball, spring and internal recess are not modeled. Their dimensions are not printed; no mechanism or retention guarantee.
5. SHNTU8 material CONFLICT: ordering table says 316 stainless steel (sintering), material table and heading say 304. Neither grade is guaranteed.
6. Section x=0 is the extrusion end face. Nominal cylindrical thread only. CI validation pending.

## The generator's spec check on the inserted part (9 of 9 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S6 2019 US p.2797 |
| PASS | length | 18 | 18.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | width | 17 | 17.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | thickness | 9 | 9.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | neck | 9.8 | 9.8000 | +-0.005 | S6 2019 US p.2797 |
| PASS | shoulder | 6 | 6.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | nominal thread hole M8 | 8 | 8.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | hole center 0 | 5.5 | 5.5000 | +-0.005 | S6 2019 US p.2797; centered in drawing |
| PASS | hole center 1 | 0 | -0.0000 | +-0.005 | S6 2019 US p.2797; centered in drawing |
| GAP | side outline (volume shown, not an outline measurement) | 0 | 1553.0856 | - | S6 2019 US p.2797 |

## Pictures (ours only)

![proof-shntu8-8-section.png](shots/proof-shntu8-8-section.png)
![proof-shntu8-8-part.png](shots/proof-shntu8-8-part.png)
![proof-shntu8-8-side.png](shots/proof-shntu8-8-side.png)

`proof-shntu8-8-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
