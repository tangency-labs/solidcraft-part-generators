# Proof: SHTNZ30-60

Generator `misumi.ofb.oil-free-bushing` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/ofb-compact-4/, the way a user gets it.

Source: MISUMI 2019 US p.450.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SHTNZ30-60    # writes .proof/SHTNZ30-60/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 4.817 mm from ours to source exceeds tolerance 0.732 mm. Declared gaps (shown, not counted as matching): flange-back undercut. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 4.817 mm. Catalog lines not modeled: max 5.033 mm (source to ours; 6030 samples). Source to ours: 95 % within 4.570 mm, mean 1.9899 mm. The drawing's line is 0.73 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| D+6 flat width | 1 | 44 | - | 44 | +0.000 | 0 | match | Printed nominal extent; no tolerance stated. Independent spec checks cover fits and mounting geometry. |
| H flange diameter Z | 1 | 63 | - | 63 | +0.000 | 0 | match | Printed nominal extent; no tolerance stated. Independent spec checks cover fits and mounting geometry. |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1315.057 mm², Iu 500814.2 mm⁴, Iv 231230.5 mm⁴ (exact integrals over 2 lines and 7 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H vertically and H (round) or nominal D+6 (compact) horizontally. Separate axis scales disclose schematic distortion; they do not establish a size-specific drawing match. Bore, mounting and graphite proportions are not guaranteed by this artwork.
2. Front artwork x/y scale ratio: 1.097557. Half-stroke uncertainty: 0.366217 mm. No drawn-only feature value or back-solve is inferred.
3. Section X=0 is the existing flange front face. Printed flange end treatments are checked from exact model edges. A front section cannot validate axial extents.
4. No independent mass or density is published in the p.450 dimension tables; no mass check or assumed density.
5. Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.

## The generator's spec check on the inserted part (35 of 35 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed bushing | 1 | 1 | - | S450 2019 US p.450 |
| PASS | L overall length | 59.8 | 59.8000 | +-0.1 | S450 2019 US p.450 |
| PASS | concentric axial surface count | >=2 | 3 | - | S450 2019 US p.450 |
| PASS | d F7 bore diameter | 30.03 | 30.0305 | +-0.0105 | S450 2019 US p.450 |
| PASS | D barrel diameter | 37.99 | 37.9875 | +-0.0125 | S450 2019 US p.450 |
| PASS | H flange diameter | 63 | 63.0000 | +-0 | S450 2019 US p.450 |
| PASS | T flange thickness | 7.95 | 7.9500 | +-0.05 | S450 2019 US p.450 |
| PASS | D+6 compact flange width | 44 | 44.0000 | +-0 | S450 2019 US p.450 |
| PASS | mounting hole count | 4 | 4 | - | S450 2019 US p.450 |
| PASS | d1 mounting clearance diameter 1 | 6.6 | 6.6000 | +-0 | S450 2019 US p.450 |
| PASS | d2 counterbore diameter 1 | 11 | 11.0000 | +-0 | S450 2019 US p.450 |
| PASS | F mounting coordinate 1 | 15 | 15.0000 | +-0 | S450 2019 US p.450 |
| PASS | A mounting coordinate 1 | 20 | 20.0000 | +-0 | S450 2019 US p.450 |
| PASS | t counterbore depth 1 | 4.2 | 4.2000 | +-0 | S450 2019 US p.450 |
| PASS | d1 mounting clearance diameter 2 | 6.6 | 6.6000 | +-0 | S450 2019 US p.450 |
| PASS | d2 counterbore diameter 2 | 11 | 11.0000 | +-0 | S450 2019 US p.450 |
| PASS | F mounting coordinate 2 | -15 | -15.0000 | +-0 | S450 2019 US p.450 |
| PASS | A mounting coordinate 2 | 20 | 20.0000 | +-0 | S450 2019 US p.450 |
| PASS | t counterbore depth 2 | 4.2 | 4.2000 | +-0 | S450 2019 US p.450 |
| PASS | d1 mounting clearance diameter 3 | 6.6 | 6.6000 | +-0 | S450 2019 US p.450 |
| PASS | d2 counterbore diameter 3 | 11 | 11.0000 | +-0 | S450 2019 US p.450 |
| PASS | F mounting coordinate 3 | 15 | 15.0000 | +-0 | S450 2019 US p.450 |
| PASS | A mounting coordinate 3 | -20 | -20.0000 | +-0 | S450 2019 US p.450 |
| PASS | t counterbore depth 3 | 4.2 | 4.2000 | +-0 | S450 2019 US p.450 |
| PASS | d1 mounting clearance diameter 4 | 6.6 | 6.6000 | +-0 | S450 2019 US p.450 |
| PASS | d2 counterbore diameter 4 | 11 | 11.0000 | +-0 | S450 2019 US p.450 |
| PASS | F mounting coordinate 4 | -15 | -15.0000 | +-0 | S450 2019 US p.450 |
| PASS | A mounting coordinate 4 | -20 | -20.0000 | +-0 | S450 2019 US p.450 |
| PASS | t counterbore depth 4 | 4.2 | 4.2000 | +-0 | S450 2019 US p.450 |
| PASS | inlet guide axial length | 1.75 | 1.7500 | +-0.75 | S450 2019 US p.450 |
| PASS | inlet guide angle | 15 | 15.0000 | +-0.005 | S450 2019 US p.450 |
| PASS | bore end rounds (2) front radial | 1.25 | 1.2500 | +-0.75 | S450 2019 US p.450 |
| PASS | bore end rounds (2) front axial | 1.25 | 1.2500 | +-0.75 | S450 2019 US p.450 |
| PASS | bore end rounds (2) back radial | 1.25 | 1.2500 | +-0.75 | S450 2019 US p.450 |
| PASS | bore end rounds (2) back axial | 1.25 | 1.2500 | +-0.75 | S450 2019 US p.450 |
| GAP | flange-back undercut | no printed size | - | - | S450 2019 US p.450 |

## Pictures (ours only)

![proof-shtnz30-60-section.png](shots/proof-shtnz30-60-section.png)
![proof-shtnz30-60-part.png](shots/proof-shtnz30-60-part.png)
![proof-shtnz30-60-end.png](shots/proof-shtnz30-60-end.png)

`proof-shtnz30-60-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
