# Proof: HFS30A5-20-500

Generator `misumi.hfs.extrusion` 0.10.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hfs-other-shapes/, the way a user gets it.

Source: MISUMI FA catalogue 2019 (US), page 2689 (PDF, the right-hand page of the two-page spread 2688 / 2689): https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFS30A5-20-500    # writes .proof/HFS30A5-20-500/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Listed differences and gaps: 10.

## Outline against the drawing

Over 12261 points of the drawing's outline: max 0.785 mm to ours, 95 % within 0.592 mm, mean 0.2659 mm; ours to the drawing: max 0.785 mm. The drawing's line is 0.33 mm wide.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Overall width | 2 | - | 23.199 | 23.2921 | +0.093 | 0.7 | match | not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference |
| Overall height | 2 | - | 23.461 | 23.2921 | -0.169 | 0.7 | match | not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference |
| Slot mouth | 1 | 6 | - | 6 | -0.000 | 0.005 | match | Details of Slot |
| Slot cavity width | 1 | 12 | - | 12 | +0.000 | 0.005 | match | Details of Slot |
| Lip thickness | 1 | 2 | - | 2 | -0.000 | 0.005 | match | Details of Slot |
| Slot depth (face to floor) | 1 | 6 | - | 6 | +0.000 | 0.005 | match | Details of Slot: 2 + 4 |
| Bore diameter | 1 | 4.2 | - | 4.2 | +0.000 | 0.005 | match | O4.2 / O3.3 on the drawing |
| Corner round R1 (arcs of that radius in ours: 1) | 1 | 1 | - | 1 | +0.000 | 0.005 | match | the printed 4-R1 / 5-R1 / 3-R1 (the model also has the cavity rounds of that radius) |
| Slot-floor centre groove depth | 1 | 0.3 | - | 0.3 | -0.000 | 0.02 | match | printed on the Slot Bottom Details (S33 p.2689): 0.3 |
| Slot-floor centre groove width at the floor (from the printed 120 degrees) | 1 | 1.0392 | - | 1.0392 | +0.000 | 0.02 | match | 2 x 0.3 x tan 60 from the printed depth and angle |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Sectional area, mm2 | 228 | 227.503 | -0.22 % | ±0.3 % | match | exact integral over the built end face; the table prints 3 figures |
| Second moment, smaller, mm4 | 8000 | 8001.553 | +0.02 % | ±1 % | match | exact integral about the centroid; printed to 2 figures (+-50) |
| Second moment, larger, mm4 | 9800 | 9842.086 | +0.43 % | ±1 % | match | exact integral about the centroid; printed to 2 figures (+-50) |
| Ix + Iy from SolidCraft's own inertia tensor, mm4 | 17800 | 17781.065 | -0.11 % | ±1 % | match | component.properties of the inserted part (a mesh integral) |

Section of the inserted part: area 227.503 mm², Iu 8001.6 mm⁴, Iv 9842.1 mm⁴ (exact integrals over 36 lines and 16 arcs of the end face).

## Differences and gaps (none hidden)

1. This section is built from the table data/shape.csv (src/free.py): closed loops of lines (a normal angle and a distance from the bore axis or the square's centre), circle arcs and lines parallel to a slot flank at the shared 1.5 web, each junction rounded where the drawing rounds it. The slot is the series' shared one (mouth 6, lip 2, cavity 12, depth 6, floor half width 2.94, R0.3 tips): the same numbers as the 2688 and 2014 pages, drawn the same here (sources.toml row 6111). The cavity walls, bosses, flanks and rounds are measured from the drawing (tier 2), so matching them again is not independent evidence; the independent evidence is the printed area and moments (section 4).
2. Lip-tip round R0.3: printed on the page's slot detail.
3. Density: the catalogue prints none, so it is set per stated material (HFS30A5: A6N01SS-T5), as the group of this page's own figures: 2.69 g/cm3 for A6N01SS-T5, back-solved from this material's printed mass and printed area (60A20, 45A20, 30A20, R404020: 2.685 to 2.693); left out: 404020, R2020 (declared area conflict). By it this shape weighs 0.612 kg/m against the printed 0.61.
4. RULING (D): the distance of the cap's inner face from the bore axis is back-solved from the printed area within the drawing's uncertainty (+-0.165 mm, half the drawn line width): the drawing reads 8.187 (sources.toml rows 6102). It is a fit to the printed area, not a measurement.
5. Printed beats drawn: the drawing puts the base face about 0.5 mm farther from the bore than the printed 10, and the second bore 0.5 mm higher than the printed (8.26) / (7.1); the printed numbers are followed, so the outline distance to the drawing shows that offset. The 30A drawing shows 25.4 degrees between the slot faces where 30 is printed: the printed 30 is used.
6. Ruling-D back-solve in numbers: drawn 8.187, used 8.023, moved 0.164 mm against u = 0.165 mm (inside it), so the back-solve accounts for 0.164 mm of the outline distance to the drawing at that face; the rest is the printed-beats-drawn offset below.
7. The printed labels that win over the drawing on this shape: the printed 10 mm from the base face to the bore axis (the drawing sits about 0.5 mm off it) and the printed 30 degrees between the slot faces (the drawing shows 25.4). The outline rows of this proof stay OUTSIDE by that offset and are not tuned.
8. Slot-floor centre groove: the page prints its depth (0.3) and its angle (120 degrees included) on the Slot Bottom Details, so the width at the floor (1.0392) is derived. The section drawings draw it 0.3 deep and 0.6 wide (90 degrees; 1.04 wide on the HFSR5-404020): the printed values are used (sources.toml row 6107).
9. Wrench access holes (S3 p.759) are valid alterations on the 5 series; the generator refuses them as not modelled here, so nothing checks a hole. End tapping is M5 depth 15 on the ringed bore(s), from the 2014 table (S2); the 2019 alteration pages (P.2862) are not available to confirm it.
10. The catalogue prints no section modulus: the Z values above have nothing to be checked against.

## The generator's spec check on the inserted part (28 of 28 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S33 p.2689 |
| PASS | overall width (Y) | 23.29 | 23.2942 | +-0.005 | S33 p.2689 '23.294' |
| PASS | overall height (Z) | 23.29 | 23.2942 | +-0.005 | S33 p.2689 '23.294' |
| PASS | length (X) | 500 | 500.0000 | +-0.005 | S33 p.2689 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S33 p.2689 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S33 p.2689 '12' |
| PASS | lip thickness | 2 | 2.0000 | +-0.005 | S33 p.2689 '2' |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot depth, slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot-floor centre groove: two flank planes in the first slot | 2 | 2 | - | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove depth | 0.3 | 0.3000 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove width | 1.039 | 1.0392 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | cross-section area vs drawing | 227.5 | 227.5031 | +-0.227503 | S33 p.2689 drawing |
| PASS | cross-section area vs published 228 | 228 | 227.5031 | +-0.684 | S33 p.2689 |
| PASS | mass per metre vs published 0.61 kg/m (consistency) | 0.61 | 0.6120 | +-0.005 | S33 p.2689 |
| PASS | moment of inertia (smaller) of the profile vs published | 8000 | 8001.5532 | +-80 | S33 p.2689 |
| PASS | moment of inertia (larger) of the profile vs published | 9800 | 9842.0858 | +-98 | S33 p.2689 |
| PASS | series-common values: no two profiles of the series carry different values for a shared dimension | yes | yes | - | data/series-common.csv |
| PASS | polar moment Ix + Iy vs published (SolidCraft inertia tensor) | 1.78e+04 | 17781.0645 | +-178 | S33 p.2689 |
| PASS | bore O4.2 at (0, 0) | yes | yes | - | S33 p.2689 |
| PASS | bore O4.2 at (6.5, -1.74) | yes | yes | - | S33 p.2689 |
| PASS | bores O4.2 (count) | 2 | 2 | - | S33 p.2689 |
| PASS | outer corners R1 (count): the printed 4-R1 | >=4 | 9 | - | S33 p.2689 |
| PASS | lip-tip and other rounds R0.3 (count; 4 are the slots' lip tips) | >=4 | 4 | - | S33 p.2689 drawing |
| PASS | rounds R1 of the outline and cavities (count, as built) | >=9 | 9 | - | S33 p.2689 drawing |
| PASS | arcs R3.98 of the outline and cavities (count) | >=1 | 1 | - | S33 p.2689 drawing |
| PASS | volume = area x L | 1.138e+05 | 113751.5333 | +-1 | derived |
| PASS | part number metadata | HFS30A5-20-500 | HFS30A5-20-500 | - | - |

## Pictures (ours only)

![proof-hfs30a5-20-500-section.png](shots/proof-hfs30a5-20-500-section.png)
![proof-hfs30a5-20-500-part.png](shots/proof-hfs30a5-20-500-part.png)
![proof-hfs30a5-20-500-end.png](shots/proof-hfs30a5-20-500-end.png)

`proof-hfs30a5-20-500-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
