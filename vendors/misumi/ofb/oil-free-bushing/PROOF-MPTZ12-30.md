# Proof: MPTZ12-30

Generator `misumi.ofb.oil-free-bushing` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ofb-round-2/, the way a user gets it.

Source: MISUMI 2019 US p.447.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof MPTZ12-30    # writes .proof/MPTZ12-30/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 2.171 mm from ours to source exceeds tolerance 0.556 mm. Declared gaps (shown, not counted as matching): flange-back undercut. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 2.171 mm. Catalog lines not modeled: max 3.126 mm (source to ours; 4020 samples). Source to ours: 95 % within 2.835 mm, mean 1.2388 mm. The drawing's line is 0.56 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| H flange diameter Y | 1 | 36 | - | 36 | +0.000 | 0 | match | Printed nominal H; no tolerance stated. Independent spec checks cover fits and mounting geometry. |
| H flange diameter Z | 1 | 36 | - | 36 | +0.000 | 0 | match | Printed nominal H; no tolerance stated. Independent spec checks cover fits and mounting geometry. |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 698.659 mm², Iu 62963.8 mm⁴, Iv 77896.2 mm⁴ (exact integrals over 0 lines and 4 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H in both axes. Bore, mounting and graphite proportions are not guaranteed by this artwork.
2. Front artwork x/y scale ratio: 1.000000. Half-stroke uncertainty: 0.277820 mm. No drawn-only feature value or back-solve is inferred.
3. Section X=0 is the existing flange front face. Printed flange end treatments are checked from exact model edges. A front section cannot validate axial extents.
4. No independent mass or density is published in the p.447 dimension tables; no mass check or assumed density.
5. Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.

## The generator's spec check on the inserted part (24 of 24 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed bushing | 1 | 1 | - | S447 2019 US p.447 |
| PASS | L overall length | 29.8 | 29.8000 | +-0.1 | S447 2019 US p.447 |
| PASS | concentric axial surface count | >=2 | 3 | - | S447 2019 US p.447 |
| PASS | d F7 bore diameter | 12.03 | 12.0250 | +-0.009 | S447 2019 US p.447 |
| PASS | D barrel diameter | 17.99 | 17.9910 | +-0.009 | S447 2019 US p.447 |
| PASS | H flange diameter | 36 | 36.0000 | +-0 | S447 2019 US p.447 |
| PASS | T flange thickness | 4.95 | 4.9500 | +-0.05 | S447 2019 US p.447 |
| PASS | mounting hole count | 2 | 2 | - | S447 2019 US p.447 |
| PASS | d1 mounting clearance diameter 1 | 4.5 | 4.5000 | +-0 | S447 2019 US p.447 |
| PASS | d2 counterbore diameter 1 | 7.5 | 7.5000 | +-0 | S447 2019 US p.447 |
| PASS | P.C.D. mounting circle 1 | 26 | 26.0000 | +-0 | S447 2019 US p.447 |
| PASS | t counterbore depth 1 | 3 | 3.0000 | +-0 | S447 2019 US p.447 |
| PASS | d1 mounting clearance diameter 2 | 4.5 | 4.5000 | +-0 | S447 2019 US p.447 |
| PASS | d2 counterbore diameter 2 | 7.5 | 7.5000 | +-0 | S447 2019 US p.447 |
| PASS | P.C.D. mounting circle 2 | 26 | 26.0000 | +-0 | S447 2019 US p.447 |
| PASS | t counterbore depth 2 | 3 | 3.0000 | +-0 | S447 2019 US p.447 |
| PASS | inlet guide axial length | 2 | 2.0000 | +-1 | S447 2019 US p.447 |
| PASS | inlet guide angle | 15 | 15.0000 | +-0.005 | S447 2019 US p.447 |
| PASS | detail A radius front | 2 | 2.0000 | +-1 | S447 2019 US p.447 |
| PASS | detail A angle front | 10 | 10.0000 | +-0.005 | S447 2019 US p.447 |
| PASS | detail A extent front | 5 | 5.0000 | +-2 | S447 2019 US p.447 |
| PASS | detail A radius back | 2 | 2.0000 | +-1 | S447 2019 US p.447 |
| PASS | detail A angle back | 10 | 10.0000 | +-0.005 | S447 2019 US p.447 |
| PASS | detail A opposite-side extent back | 3 | 3.0000 | +-1 | S447 2019 US p.447 |
| GAP | flange-back undercut | no printed size | - | - | S447 2019 US p.447 |

## Pictures (ours only)

![proof-mptz12-30-section.png](shots/proof-mptz12-30-section.png)
![proof-mptz12-30-part.png](shots/proof-mptz12-30-part.png)
![proof-mptz12-30-end.png](shots/proof-mptz12-30-end.png)

`proof-mptz12-30-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
