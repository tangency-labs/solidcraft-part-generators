# Proof: HFS5-2020-500

Generator `misumi.hfs.extrusion` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hfs-extrusion/, the way a user gets it.

Source: MISUMI FA catalogue 2014, page 2-529: https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFS5-2020-500    # writes .proof/HFS5-2020-500/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything checked matches within its stated tolerance. Listed differences and gaps: 6.

## Outline against the drawing

Over 14874 points of the drawing's outline: max 0.007 mm to ours, 95 % within 0.007 mm, mean 0.0009 mm; ours to the drawing: max 0.007 mm. The drawing's line is 0.30 mm wide.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Overall width | 1 | 20 | - | 20 | +0.000 | 0.005 | match | the drawing's scale is set from this |
| Overall height | 1 | 20 | - | 20 | +0.000 | 0.005 | match | the drawing's scale is set from this |
| Slot mouth | 1 | 6 | 6 | 6 | +0.000 | 0.005 | match | - |
| Slot cavity width | 1 | 12 | 12.001 | 12 | +0.000 | 0.005 | match | - |
| Lip thickness | 1 | 2 | 2.001 | 2 | +0.000 | 0.005 | match | - |
| Slot depth (face to floor) | 1 | 6 | 6 | 6 | +0.000 | 0.005 | match | - |
| Core between opposite slot floors | 1 | 8 | 8 | 8 | +0.000 | 0.005 | match | - |
| Centre bore diameter | 1 | 4.2 | 4.199 | 4.2 | +0.000 | 0.005 | match | - |
| Outer corner radius (count in ours: 4) | 1 | 1 | 1 | 1 | +0.000 | 0.005 | match | - |
| Lip-tip round (count in ours: 8) | 2 | - | 0.3 | 0.3 | +0.000 | 0.05 | match | drawn as an arc here, not sized; R0.3 printed in S5 p.756 |
| Cavity wall end / 45 degree flank start (from the face) | 2 | - | 2.94 | 2.93 | -0.010 | 0.05 | match | read from this drawing when the generator was written |
| Slot floor half width | 2 | - | 2.939 | 2.93 | -0.009 | 0.05 | match | read from this drawing when the generator was written |
| Slot-floor centre groove depth | 2 | - | 0.3 | 0.3 | -0.000 | 0.02 | match | drawn, not dimensioned; measured from this drawing |
| Slot-floor centre groove width | 2 | - | 0.6 | 0.6 | +0.000 | 0.02 | match | drawn, not dimensioned; measured from this drawing |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Sectional area, mm2 | 183 | 182.472 | -0.29 % | ±0.3 % | match | exact integral over the built end face; the table prints 3 figures |
| Mass, kg/m (area x 2.7 g/cm3) | 0.5 | 0.493 | -1.46 % | ±10 % | match | half a unit of the printed digit; the catalogue prints no density |
| Second moment, smaller, mm4 | 7420 | 7427.139 | +0.10 % | ±1 % | match | exact integral about the centroid; 3 printed figures |
| Second moment, larger, mm4 | 7420 | 7427.139 | +0.10 % | ±1 % | match | exact integral about the centroid; 3 printed figures |
| Ix + Iy from SolidCraft's own inertia tensor, mm4 | 14840 | 14788.977 | -0.34 % | ±1 % | match | component.properties of the inserted part (a mesh integral) |

Section of the inserted part: area 182.472 mm², Iu 7427.1 mm⁴, Iv 7427.1 mm⁴ (exact integrals over 56 lines and 13 arcs of the end face).

## Differences and gaps (none hidden)

1. Cavity wall end (2.93) and slot floor half width (2.93) are not printed: they were read from this drawing when the generator was written, so matching it again is not independent evidence.
2. Lip-tip round R0.3: drawn as an arc but not sized on this page; R0.3 is printed on a 5 series section in S5 p.756 (sources.toml row 13).
3. Density: the catalogue prints none; mass uses 2.7 g/cm3.
4. Slot-floor centre groove (0.3 deep x 0.6 wide): drawn but not dimensioned; modelled from the drawing's scale and marked so in the part text. It removes 0.36 mm2 of section.
5. The independent area moved the wrong way with the groove: the catalogue prints 183 mm2, a whole number, so it means 182.5 to 183.5. Without the groove the section is 182.83 mm2 (inside that range); with it, 182.47 mm2, just outside. This is evidence that MISUMI's printed area may not include the groove, or that the groove is smaller than the drawing shows. The groove stays modelled (a drawn feature is taken from the drawing's scale and marked), and the area is still within the 0.3 % band used for every printed area.
6. The catalogue prints no section modulus: the Z values above have nothing to be checked against.

## The generator's spec check on the inserted part (24 of 24 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S1 p.529 |
| PASS | overall width (Y) | 20 | 20.0000 | +-0.005 | S1 p.529 '20' |
| PASS | overall height (Z) | 20 | 20.0000 | +-0.005 | S1 p.529 '20' |
| PASS | length (X) | 500 | 500.0000 | +-0.005 | S1 p.529 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S1 p.529 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S1 p.529 '12' |
| PASS | lip thickness | 2 | 2.0000 | +-0.005 | S1 p.529 '2' |
| PASS | core width (slot floor to floor) | 8 | 8.0000 | +-0.005 | S1 p.529 core |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S1 p.529 depth '6' |
| PASS | slot-floor centre groove: 45 degree planes in the top slot | 2 | 2 | - | S1 p.529 drawing |
| PASS | slot-floor centre groove depth | 0.3 | 0.3000 | +-0.005 | S1 p.529 drawing |
| PASS | slot-floor centre groove width | 0.6 | 0.6000 | +-0.005 | S1 p.529 drawing |
| PASS | cross-section area vs drawing | 182.5 | 182.4723 | +-0.182472 | S1 p.529 drawing |
| PASS | cross-section area vs published 183 | 183 | 182.4723 | +-0.549 | S22 p.529 |
| PASS | mass per metre vs published 0.5 kg/m | 0.5 | 0.4945 | +-0.05 | S22 p.529 |
| PASS | moment of inertia (smaller) of the profile vs published | 7420 | 7427.1703 | +-74.2 | S22 p.529 |
| PASS | moment of inertia (larger) of the profile vs published | 7420 | 7427.1703 | +-74.2 | S22 p.529 |
| PASS | polar moment Ix + Iy vs published (SolidCraft inertia tensor) | 1.484e+04 | 14788.9770 | +-148.4 | S22 p.529 |
| PASS | bore O4.2 at (0, 0) | yes | yes | - | S1 p.529 |
| PASS | bores O4.2 (count) | 1 | 1 | - | S1 p.529 |
| PASS | outer corners R1 (count) | 4 | 4 | - | S1 p.529 |
| PASS | lip-tip rounds R0.3 (count) | >=8 | 8 | - | S1 p.529 drawing |
| PASS | volume = area x L | 9.124e+04 | 91236.1279 | +-1 | derived |
| PASS | part number metadata | HFS5-2020-500 | HFS5-2020-500 | - | - |

## Pictures (ours only)

![proof-section.png](shots/proof-section.png)
![proof-part.png](shots/proof-part.png)
![proof-end.png](shots/proof-end.png)

`proof-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
