# Proof: SHFZ30-50

Generator `misumi.ofb.oil-free-bushing` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ofb-bronze-shoulder/, the way a user gets it.

Source: MISUMI 2019 US p.449.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SHFZ30-50    # writes .proof/SHFZ30-50/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 4.828 mm from ours to source exceeds tolerance 0.718 mm. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 4.828 mm. Catalog lines not modeled: max 4.827 mm (source to ours; 1608 samples). Source to ours: 95 % within 4.826 mm, mean 2.6140 mm. The drawing's line is 0.72 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| H flange diameter Y | 1 | 50 | - | 50 | +0.000 | 0 | match | Printed H nominal or D fit limits; independent checks cover bore and axial dimensions. |
| H flange diameter Z | 1 | 50 | - | 50 | +0.000 | 0 | match | Printed H nominal or D fit limits; independent checks cover bore and axial dimensions. |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1069.009 mm², Iu 232521.2 mm⁴, Iv 232521.2 mm⁴ (exact integrals over 0 lines and 2 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H (shoulder) or D (straight) in both axes. Bore and end-detail proportions are not guaranteed by this artwork.
2. Front artwork x/y scale ratio: 0.999975. Half-stroke uncertainty: 0.359238 mm. No drawn-only feature value or back-solve is inferred.
3. Section X=0 is the existing front face. Printed end treatments remain GAPs in the independent checker. A front section cannot validate axial extents.
4. No independent mass or density is published in the p.449 dimension tables; no mass check or assumed density.
5. Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.

## The generator's spec check on the inserted part (15 of 15 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed bushing | 1 | 1 | - | S449 2019 US p.449 |
| PASS | L overall length | 49.8 | 49.8000 | +-0.1 | S449 2019 US p.449 |
| PASS | concentric axial surface count | >=2 | 3 | - | S449 2019 US p.449 |
| PASS | d bore diameter | 30.05 | 30.0505 | +-0.0105 | S449 2019 US p.449 |
| PASS | D barrel diameter | 40.04 | 40.0420 | +-0.008 | S449 2019 US p.449 |
| PASS | N radial wall | 4.996 | 4.9958 | +-0.00925 | S449 2019 US p.449 |
| PASS | H flange diameter | 50 | 50.0000 | +-0 | S449 2019 US p.449 |
| PASS | t flange thickness | 4.95 | 4.9500 | +-0.05 | S449 2019 US p.449 |
| PASS | bore end rounds (2) left | 1.25 | 1.2500 | +-0.75 | S449 2019 US p.449 |
| PASS | bore end rounds (2) right | 1.25 | 1.2500 | +-0.75 | S449 2019 US p.449 |
| PASS | shoulder root round | 0.4 | 0.4000 | +-0.1 | S449 2019 US p.449 |
| PASS | flange outer chamfers (2)0 | 0.4 | 0.4000 | +-0.1 | S449 2019 US p.449 |
| PASS | flange outer chamfers (2)1 | 0.4 | 0.4000 | +-0.1 | S449 2019 US p.449 |
| PASS | inlet guide angle | 15 | 15.0000 | +-0.005 | S449 2019 US p.449 |
| PASS | inlet guide axial length | 1.75 | 1.7500 | +-0.75 | S449 2019 US p.449 |

## Pictures (ours only)

![proof-shfz30-50-section.png](shots/proof-shfz30-50-section.png)
![proof-shfz30-50-part.png](shots/proof-shfz30-50-part.png)
![proof-shfz30-50-end.png](shots/proof-shfz30-50-end.png)

`proof-shfz30-50-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
