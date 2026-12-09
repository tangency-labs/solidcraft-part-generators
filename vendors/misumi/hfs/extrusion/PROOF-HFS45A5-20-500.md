# Proof: HFS45A5-20-500

Generator `misumi.hfs.extrusion` 0.10.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hfs-other-shapes/, the way a user gets it.

Source: MISUMI FA catalogue 2019 (US), page 2689 (PDF, the right-hand page of the two-page spread 2688 / 2689): https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFS45A5-20-500    # writes .proof/HFS45A5-20-500/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Second moment, smaller, mm4; Second moment, larger, mm4; Ix + Iy from SolidCraft's own inertia tensor, mm4; moment of inertia (smaller) of the profile vs published; moment of inertia (larger) of the profile vs published; polar moment Ix + Iy vs published (SolidCraft inertia tensor). Listed differences and gaps: 14.

## Outline against the drawing

Over 12060 points of the drawing's outline: max 0.628 mm to ours, 95 % within 0.589 mm, mean 0.1489 mm; ours to the drawing: max 0.589 mm. The drawing's line is 0.33 mm wide.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Overall width | 2 | - | 24.221 | 24.1055 | -0.116 | 0.7 | match | not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference |
| Overall height | 2 | - | 24.779 | 24.1055 | -0.673 | 0.7 | match | not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference |
| Slot mouth | 1 | 6 | - | 6 | -0.000 | 0.005 | match | Details of Slot |
| Slot cavity width | 1 | 12 | - | 12 | +0.000 | 0.005 | match | Details of Slot |
| Lip thickness | 1 | 2 | - | 2 | -0.000 | 0.005 | match | Details of Slot |
| Slot depth (face to floor) | 1 | 6 | - | 6 | +0.000 | 0.005 | match | Details of Slot: 2 + 4 |
| Bore diameter | 1 | 4.2 | - | 4.2 | +0.000 | 0.005 | match | O4.2 / O3.3 on the drawing |
| Corner round R1 (arcs of that radius in ours: 6) | 1 | 1 | - | 1 | +0.000 | 0.005 | match | the printed 4-R1 / 5-R1 / 3-R1 (the model also has the cavity rounds of that radius) |
| Slot-floor centre groove depth | 1 | 0.3 | - | 0.3 | -0.000 | 0.02 | match | printed on the Slot Bottom Details (S33 p.2689): 0.3 |
| Slot-floor centre groove width at the floor (from the printed 120 degrees) | 1 | 1.0392 | - | 1.0392 | +0.000 | 0.02 | match | 2 x 0.3 x tan 60 from the printed depth and angle |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Sectional area, mm2 | 221 | 220.778 | -0.10 % | ±0.3 % | match | exact integral over the built end face; the table prints 3 figures |
| Second moment, smaller, mm4 | 8200 | 8589.683 | +4.75 % | ±0.61 % | **CONFLICT** | exact integral about the centroid; printed to 2 figures (+-50) SOURCE CONFLICT: the printed Ix = 0.82 x 10^4 and Iy = 0.92 x 10^4 (bands 8150 to 8250 and 9150 to 9250) cannot be reached together with the printed area 221 mm2 (band 220.5 to 221.5): our section gives area 220.78, Ix = 8590 (+4.8 %) and Iy = 9466 (+2.9 %); the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) moved within u = 0.165 mm lower the moments only at the cost of the area, and the closest compromise of the three bands (least squares, all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. The printed 10 (base to bore axis) and 20 and the printed 45 degrees are followed where the drawing shows 10.59 and 10.02: the section with the drawn slot-face distance 10.534 is the one that holds the printed area |
| Second moment, larger, mm4 | 9200 | 9465.833 | +2.89 % | ±0.543 % | **CONFLICT** | exact integral about the centroid; printed to 2 figures (+-50) SOURCE CONFLICT: the printed Ix = 0.82 x 10^4 and Iy = 0.92 x 10^4 (bands 8150 to 8250 and 9150 to 9250) cannot be reached together with the printed area 221 mm2 (band 220.5 to 221.5): our section gives area 220.78, Ix = 8590 (+4.8 %) and Iy = 9466 (+2.9 %); the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) moved within u = 0.165 mm lower the moments only at the cost of the area, and the closest compromise of the three bands (least squares, all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. The printed 10 (base to bore axis) and 20 and the printed 45 degrees are followed where the drawing shows 10.59 and 10.02: the section with the drawn slot-face distance 10.534 is the one that holds the printed area |
| Ix + Iy from SolidCraft's own inertia tensor, mm4 | 17400 | 17990.239 | +3.39 % | ±0.575 % | **CONFLICT** | component.properties of the inserted part (a mesh integral) SOURCE CONFLICT: the printed Ix = 0.82 x 10^4 and Iy = 0.92 x 10^4 (bands 8150 to 8250 and 9150 to 9250) cannot be reached together with the printed area 221 mm2 (band 220.5 to 221.5): our section gives area 220.78, Ix = 8590 (+4.8 %) and Iy = 9466 (+2.9 %); the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) moved within u = 0.165 mm lower the moments only at the cost of the area, and the closest compromise of the three bands (least squares, all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. The printed 10 (base to bore axis) and 20 and the printed 45 degrees are followed where the drawing shows 10.59 and 10.02: the section with the drawn slot-face distance 10.534 is the one that holds the printed area |

Section of the inserted part: area 220.778 mm², Iu 8589.7 mm⁴, Iv 9465.8 mm⁴ (exact integrals over 36 lines and 15 arcs of the end face).

## Differences and gaps (none hidden)

1. This section is built from the table data/shape.csv (src/free.py): closed loops of lines (a normal angle and a distance from the bore axis or the square's centre), circle arcs and lines parallel to a slot flank at the shared 1.5 web, each junction rounded where the drawing rounds it. The slot is the series' shared one (mouth 6, lip 2, cavity 12, depth 6, floor half width 2.94, R0.3 tips): the same numbers as the 2688 and 2014 pages, drawn the same here (sources.toml row 6111). The cavity walls, bosses, flanks and rounds are measured from the drawing (tier 2), so matching them again is not independent evidence; the independent evidence is the printed area and moments (section 4).
2. Lip-tip round R0.3: printed on the page's slot detail.
3. Density: the catalogue prints none, so it is set per stated material (HFS45A5: A6N01SS-T5), as the group of this page's own figures: 2.69 g/cm3 for A6N01SS-T5, back-solved from this material's printed mass and printed area (60A20, 45A20, 30A20, R404020: 2.685 to 2.693); left out: 404020, R2020 (declared area conflict). By it this shape weighs 0.594 kg/m against the printed 0.59.
4. RULING (D): the distance of the left wall's inner face from the bore axis is back-solved from the printed area within the drawing's uncertainty (+-0.165 mm, half the drawn line width): the drawing reads 8.113 (sources.toml rows 6102). It is a fit to the printed area, not a measurement.
5. Printed beats drawn: the drawing puts the base face about 0.5 mm farther from the bore than the printed 10, and the second bore 0.5 mm higher than the printed (8.26) / (7.1); the printed numbers are followed, so the outline distance to the drawing shows that offset. The 30A drawing shows 25.4 degrees between the slot faces where 30 is printed: the printed 30 is used.
6. Ruling-D back-solve in numbers: drawn 8.113, used 8, moved 0.113 mm against u = 0.165 mm (inside it), so the back-solve accounts for 0.113 mm of the outline distance to the drawing at that face; the rest is the printed-beats-drawn offset below.
7. The printed labels that win over the drawing on this shape: the printed 10 mm from the base face to the bore axis (the drawing sits about 0.5 mm off it) and the printed 45 degrees. The outline rows of this proof stay OUTSIDE by that offset and are not tuned.
8. Declared conflict, smaller second moment: vendor 8200 mm4, ours 8590 mm4, +4.75 %.
9. Declared conflict, larger second moment: vendor 9200 mm4, ours 9466 mm4, +2.89 %.
10. No single drawn value reconciles the vendor's printed figures: the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) were each moved up to u = 0.165 mm and jointly; they lower the moments only at the cost of the area, and the closest compromise of the area and both moment bands (all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. The printed 10, 20 and 45 degrees are followed; the 8.0 wall is already a ruling-D back-solve.
11. SOURCE CONFLICT, moments (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the printed Ix = 0.82 x 10^4 and Iy = 0.92 x 10^4 (bands 8150 to 8250 and 9150 to 9250) cannot be reached together with the printed area 221 mm2 (band 220.5 to 221.5): our section gives area 220.78, Ix = 8590 (+4.8 %) and Iy = 9466 (+2.9 %); the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) moved within u = 0.165 mm lower the moments only at the cost of the area, and the closest compromise of the three bands (least squares, all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. The printed 10 (base to bore axis) and 20 and the printed 45 degrees are followed where the drawing shows 10.59 and 10.02: the section with the drawn slot-face distance 10.534 is the one that holds the printed area
12. Slot-floor centre groove: the page prints its depth (0.3) and its angle (120 degrees included) on the Slot Bottom Details, so the width at the floor (1.0392) is derived. The section drawings draw it 0.3 deep and 0.6 wide (90 degrees; 1.04 wide on the HFSR5-404020): the printed values are used (sources.toml row 6107).
13. Wrench access holes (S3 p.759) are valid alterations on the 5 series; the generator refuses them as not modelled here, so nothing checks a hole. End tapping is M5 depth 15 on the ringed bore(s), from the 2014 table (S2); the 2019 alteration pages (P.2862) are not available to confirm it.
14. The catalogue prints no section modulus: the Z values above have nothing to be checked against.

## The generator's spec check on the inserted part (26 of 26 pass, 3 declared source conflicts)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S33 p.2689 |
| PASS | overall width (Y) | 24.11 | 24.1055 | +-0.005 | S33 p.2689 '24.106' |
| PASS | overall height (Z) | 24.11 | 24.1055 | +-0.005 | S33 p.2689 '24.106' |
| PASS | length (X) | 500 | 500.0000 | +-0.005 | S33 p.2689 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S33 p.2689 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S33 p.2689 '12' |
| PASS | lip thickness | 2 | 2.0000 | +-0.005 | S33 p.2689 '2' |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot depth, slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot-floor centre groove: two flank planes in the first slot | 2 | 2 | - | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove depth | 0.3 | 0.3000 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove width | 1.039 | 1.0392 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | cross-section area vs drawing | 220.8 | 220.7780 | +-0.220778 | S33 p.2689 drawing |
| PASS | cross-section area vs published 221 | 221 | 220.7780 | +-0.663 | S33 p.2689 |
| PASS | mass per metre vs published 0.59 kg/m (consistency) | 0.59 | 0.5939 | +-0.005 | S33 p.2689 |
| CONFLICT | moment of inertia (smaller) of the profile vs published | 8200 | 8589.6832 | +-50 | S33 p.2689 |
| CONFLICT | moment of inertia (larger) of the profile vs published | 9200 | 9465.8326 | +-50 | S33 p.2689 |
| PASS | series-common values: no two profiles of the series carry different values for a shared dimension | yes | yes | - | data/series-common.csv |
| CONFLICT | polar moment Ix + Iy vs published (SolidCraft inertia tensor) | 1.74e+04 | 17990.2393 | +-100 | S33 p.2689 |
| PASS | bore O4.2 at (0, 0) | yes | yes | - | S33 p.2689 |
| PASS | bore O4.2 at (7, -2.9) | yes | yes | - | S33 p.2689 |
| PASS | bores O4.2 (count) | 2 | 2 | - | S33 p.2689 |
| PASS | outer corners R1 (count): the printed 4-R1 | >=4 | 6 | - | S33 p.2689 |
| PASS | lip-tip and other rounds R0.3 (count; 4 are the slots' lip tips) | >=4 | 4 | - | S33 p.2689 drawing |
| PASS | rounds R1 of the outline and cavities (count, as built) | >=6 | 6 | - | S33 p.2689 drawing |
| PASS | arcs R2.5 of the outline and cavities (count) | >=2 | 2 | - | S33 p.2689 drawing |
| PASS | arcs R3.99 of the outline and cavities (count) | >=1 | 1 | - | S33 p.2689 drawing |
| PASS | volume = area x L | 1.104e+05 | 110389.0127 | +-1 | derived |
| PASS | part number metadata | HFS45A5-20-500 | HFS45A5-20-500 | - | - |

## Pictures (ours only)

![proof-hfs45a5-20-500-section.png](shots/proof-hfs45a5-20-500-section.png)
![proof-hfs45a5-20-500-part.png](shots/proof-hfs45a5-20-500-part.png)
![proof-hfs45a5-20-500-end.png](shots/proof-hfs45a5-20-500-end.png)

`proof-hfs45a5-20-500-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
