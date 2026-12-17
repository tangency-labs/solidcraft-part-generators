# Proof: MPBZ10-15

Generator `misumi.ofb.oil-free-bushing` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ofb-straight/, the way a user gets it.

Source: MISUMI 2019 US p.442.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof MPBZ10-15    # writes .proof/MPBZ10-15/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.758 mm from ours to source exceeds tolerance 0.208 mm. Declared gaps (shown, not counted as matching): surface roughness. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.758 mm. Catalog lines not modeled: max 0.835 mm (source to ours; 1608 samples). Source to ours: 95 % within 0.835 mm, mean 0.6144 mm. The drawing's line is 0.21 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| D outside diameter Y | 1 | 14.0125 | - | 14.0125 | +0.000 | 0.006 | match | Printed m6 limits; measured on the inserted body. Bore and end details require the independent spec check. |
| D outside diameter Z | 1 | 14.0125 | - | 14.0125 | +0.000 | 0.006 | match | Printed m6 limits; measured on the inserted body. Bore and end details require the independent spec check. |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 14.626 mm², Iu 302.1 mm⁴, Iv 302.1 mm⁴ (exact integrals over 0 lines and 2 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic overlay only: shared schematic front artwork, scaled separately for each listed size using printed D in both axes. Bore proportions are not guaranteed by this artwork; printed F7/m6 limits win.
2. Front artwork x/y scale ratio: 1.000026. Half-stroke outline uncertainty: 0.103992 mm. No drawn-only feature value or back-solve is inferred.
3. Section X=0 is the existing front face. End treatments and inlet guides remain unmodeled GAPs in the independent checker; this front overlay cannot validate their axial extents.
4. No independent mass or density is published on printed US p.442; no mass check or assumed density.
5. SolidCraft insertion, native section extraction and the rendered overlay require CI validation. No public proof is claimed by this hook alone.

## The generator's spec check on the inserted part (21 of 21 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed bushing | 1 | 1 | - | S442 2019 US p.442 |
| PASS | L overall length | 14.8 | 14.8000 | +-0.1 | S442 2019 US p.442 |
| PASS | D outside diameter axis 1 | 14.01 | 14.0125 | +-0.0055 | S442 2019 US p.442 |
| PASS | D outside diameter axis 2 | 14.01 | 14.0125 | +-0.0055 | S442 2019 US p.442 |
| PASS | two concentric axial cylindrical surfaces | >=2 | 2 | - | S442 2019 US p.442 |
| PASS | cylinder 0 center axis 1 | 0 | 0.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | cylinder 0 center axis 2 | 0 | 0.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | cylinder 1 center axis 1 | 0 | 0.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | cylinder 1 center axis 2 | 0 | 0.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | d bore diameter | 10.02 | 10.0205 | +-0.0075 | S442 2019 US p.442 |
| PASS | D cylindrical outside diameter | 14.01 | 14.0125 | +-0.0055 | S442 2019 US p.442 |
| PASS | N radial wall | 1.996 | 1.9960 | +-0.0065 | S442 2019 US p.442 |
| PASS | end radius R left | 2 | 1.0500 | +-1 | S442 2019 US p.442 |
| PASS | end angle | 10 | 10.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | end axial extent | 2 | 2.0000 | +-2 | S442 2019 US p.442 |
| PASS | end radius R right | 2 | 1.0500 | +-1 | S442 2019 US p.442 |
| PASS | end angle | 10 | 10.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | end axial extent | 2 | 2.0000 | +-2 | S442 2019 US p.442 |
| PASS | outer edge chamfer C | 0.4 | 0.4000 | +-0.1 | S442 2019 US p.442 |
| PASS | inlet angle | 15 | 15.0000 | +-0.005 | S442 2019 US p.442 |
| PASS | inlet axial extent | 2 | 2.0000 | +-1 | S442 2019 US p.442 |
| GAP | surface roughness | printed finish | - | - | S442 2019 US p.442 |

## Pictures (ours only)

![proof-mpbz10-15-section.png](shots/proof-mpbz10-15-section.png)
![proof-mpbz10-15-part.png](shots/proof-mpbz10-15-part.png)
![proof-mpbz10-15-end.png](shots/proof-mpbz10-15-end.png)

`proof-mpbz10-15-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
