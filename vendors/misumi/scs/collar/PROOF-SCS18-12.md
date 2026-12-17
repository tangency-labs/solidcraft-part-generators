# Proof: SCS18-12

Generator `misumi.scs.collar` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/scs-slit/, the way a user gets it.

Source: MISUMI 2019 US p.332, standard collar front view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SCS18-12    # writes .proof/SCS18-12/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.994 mm from ours to source exceeds tolerance 0.385 mm. Declared gaps (shown, not counted as matching): perpendicularity; included clamp screw count; surface roughness, marked faces; surface roughness, unmarked faces. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 0.994 mm. Catalog lines not modeled: max 1.999 mm (source to ours; 4221 samples). Source to ours: 95 % within 1.991 mm, mean 0.9242 mm. The drawing's line is 0.38 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| D1 body envelope (X) | 1 | 40 | - | 40 | -0.000 | 0.1 | match | US332 p.332: printed D1 +/-0.1 mm. Measured on the inserted body, across X, clear of the slit; the end-face outline lies inside the end chamfer. |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 869.576 mm², Iu 99120.1 mm⁴, Iv 107092.6 mm⁴ (exact integrals over 5 lines and 5 arcs of the end face).

## Differences and gaps (none hidden)

1. US332 p.332: front view at the existing Z=0 end face; no axis swap.
2. The common schematic is scaled separately to each size. Both axes use the printed D1 diameter; these are not two independent printed dimensions. Independent two-dimension scale calibration remains a declared GAP.
3. Schematic x/y scale ratio: 1.017590834399927. One ratio does not establish that the bore and slit are drawn to scale.
4. Half-stroke uncertainty in mm at the retained isotropic scale: 0.19239730543739117. No drawn-only dimension is inferred, back-solved, or used to tune geometry.
5. D=18, B=12, D1=40 mm are printed table values. The common artwork does not independently verify the bore ratio of every size.
6. Printed chamfers and nominal clamp-thread cylinders require independent spec checks. The outline comparison is diagnostic; no drawing-match claim is made.
7. No mass or density is printed in the cited p.332 dimensional table; no mass check or assumed density is introduced.

## The generator's spec check on the inserted part (23 of 23 pass, 4 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | D | 18.03 | 18.0300 | +-0.0200001 | US332 2019 US p.332 |
| PASS | B | 12 | 12.0000 | +-0.1 | US332 2019 US p.332 |
| PASS | D1 | 40 | 40.0000 | +-0.1 | US332 2019 US p.332 |
| PASS | d | 5.5 | 5.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | R | 4.5 | 4.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | W | 3 | 3.0000 | +-1e-07 | US332 2019 US p.332 |
| PASS | X | 14 | 14.0000 | +-1e-07 | US332 2019 US p.332 |
| PASS | Y | 7 | 7.0000 | +-1e-07 | US332 2019 US p.332 |
| PASS | Z | 13.5 | 13.0000 | +-0.5 | US332 2019 US p.332 |
| PASS | screw axial position | 6 | 6.0000 | +-1e-07 | US332 2019 US p.332 |
| PASS | counterbore diameter | 9 | 9.0000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer outer bottom radial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer outer bottom axial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer outer top radial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer outer top axial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer bore bottom radial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer bore bottom axial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer bore top radial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | chamfer bore top axial | 0.5 | 0.5000 | +-1e-07 | US332 2019 US p.332 |
| PASS | M clamp thread | 5 | 5.0000 | +-1e-07 | US332 2019 US p.332 |
| GAP | perpendicularity | 0.02 | - | - | US332 2019 US p.332 |
| GAP | included clamp screw count | 1 count | - | - | US332 2019 US p.332 |
| GAP | surface roughness, marked faces | 6.3 um | - | - | US332 2019 US p.332 |
| GAP | surface roughness, unmarked faces | 25 um | - | - | US332 2019 US p.332 |
| PASS | inserted closed bodies | 1 | 1 | - | US332 2019 US p.332 |
| PASS | slit walls clamp side | yes | yes | - | US332 2019 US p.332 |
| PASS | slit walls relief side | yes | yes | - | US332 2019 US p.332 |

## Pictures (ours only)

![proof-scs18-12-section.png](shots/proof-scs18-12-section.png)
![proof-scs18-12-part.png](shots/proof-scs18-12-part.png)

`proof-scs18-12-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
