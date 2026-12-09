# Proof: HFSR5-2020-500

Generator `misumi.hfs.extrusion` 0.10.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hfs-other-shapes/, the way a user gets it.

Source: MISUMI FA catalogue 2019 (US), page 2689 (PDF, the right-hand page of the two-page spread 2688 / 2689): https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFSR5-2020-500    # writes .proof/HFSR5-2020-500/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Sectional area, mm2; Second moment, smaller, mm4; Second moment, larger, mm4; Ix + Iy from SolidCraft's own inertia tensor, mm4; cross-section area vs published 153; mass per metre vs published 0.42 kg/m (consistency); moment of inertia (smaller) of the profile vs published; moment of inertia (larger) of the profile vs published; polar moment Ix + Iy vs published (SolidCraft inertia tensor). Listed differences and gaps: 14.

## Outline against the drawing

Over 16884 points of the drawing's outline: max 0.110 mm to ours, 95 % within 0.004 mm, mean 0.0033 mm; ours to the drawing: max 0.100 mm. The drawing's line is 0.34 mm wide.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Overall width | 1 | 20 | 20 | 20 | +0.000 | 0.005 | match | printed (the drawing's scale is set from it) |
| Overall height | 1 | 20 | 20 | 20 | +0.000 | 0.005 | match | printed (the drawing's scale is set from it) |
| Slot mouth | 1 | 6 | - | 6 | -0.000 | 0.005 | match | Details of Slot |
| Slot cavity width | 1 | 12 | - | 12 | +0.000 | 0.005 | match | Details of Slot |
| Lip thickness | 1 | 2 | - | 2 | -0.000 | 0.005 | match | Details of Slot |
| Slot depth (face to floor) | 1 | 6 | - | 6 | +0.000 | 0.005 | match | Details of Slot: 2 + 4 |
| Bore diameter | 1 | 3.3 | - | 3.3 | +0.000 | 0.005 | match | O4.2 / O3.3 on the drawing |
| Corner round R1 (arcs of that radius in ours: 3) | 1 | 1 | - | 1 | +0.000 | 0.005 | match | the printed 4-R1 / 5-R1 / 3-R1 (the model also has the cavity rounds of that radius) |
| Slot-floor centre groove depth | 1 | 0.3 | - | 0.3 | -0.000 | 0.02 | match | printed on the Slot Bottom Details (S33 p.2689): 0.3 |
| Slot-floor centre groove width at the floor (from the printed 120 degrees) | 1 | 1.0392 | - | 1.0392 | +0.000 | 0.02 | match | 2 x 0.3 x tan 60 from the printed depth and angle |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Sectional area, mm2 | 153 | 149.449 | -2.32 % | ±0.3 % | **CONFLICT** | exact integral over the built end face; the table prints 3 figures SOURCE CONFLICT: the printed area 153 mm2 (band 152.5 to 153.5) cannot be reached together with the printed moments Ix = Iy = 0.57 x 10^4 (band 5650 to 5750): our section gives 149.45 mm2 and 5524 mm4; the five drawn-only dimensions of the cavity (the boss radius, the bore opening sides and the slot webs positions) moved within u = 0.165 mm reach an area of 152.5 at best, and then the moments are 5546, 104 below their band, and the closest compromise (all five at their bounds) leaves the moments 151 mm4 below it. The printed R15, the printed 1 (arc wall), O3.3 and the shared slot values are not moved |
| Second moment, smaller, mm4 | 5700 | 5524.212 | -3.08 % | ±0.877 % | **CONFLICT** | exact integral about the centroid; printed to 2 figures (+-50) SOURCE CONFLICT: part of the area conflict: our section gives Ix = Iy = 5524 mm4, 3.1 % below the printed 0.57 x 10^4 (5700), outside the 1 % band; with all five drawn-only dimensions at their bounds the moments reach 5546 at most, still below the printed band (5650 to 5750) |
| Second moment, larger, mm4 | 5700 | 5524.212 | -3.08 % | ±0.877 % | **CONFLICT** | exact integral about the centroid; printed to 2 figures (+-50) SOURCE CONFLICT: part of the area conflict: our section gives Ix = Iy = 5524 mm4, 3.1 % below the printed 0.57 x 10^4 (5700), outside the 1 % band; with all five drawn-only dimensions at their bounds the moments reach 5546 at most, still below the printed band (5650 to 5750) |
| Ix + Iy from SolidCraft's own inertia tensor, mm4 | 11400 | 10999.326 | -3.51 % | ±0.877 % | **CONFLICT** | component.properties of the inserted part (a mesh integral) SOURCE CONFLICT: part of the area conflict: our section gives Ix = Iy = 5524 mm4, 3.1 % below the printed 0.57 x 10^4 (5700), outside the 1 % band; with all five drawn-only dimensions at their bounds the moments reach 5546 at most, still below the printed band (5650 to 5750) |

Section of the inserted part: area 149.449 mm², Iu 5524.2 mm⁴, Iv 5524.2 mm⁴ (exact integrals over 34 lines and 20 arcs of the end face).

## Differences and gaps (none hidden)

1. This section is built from the table data/shape.csv (src/free.py): closed loops of lines (a normal angle and a distance from the bore axis or the square's centre), circle arcs and lines parallel to a slot flank at the shared 1.5 web, each junction rounded where the drawing rounds it. The slot is the series' shared one (mouth 6, lip 2, cavity 12, depth 6, floor half width 2.94, R0.3 tips): the same numbers as the 2688 and 2014 pages, drawn the same here (sources.toml row 6111). The cavity walls, bosses, flanks and rounds are measured from the drawing (tier 2), so matching them again is not independent evidence; the independent evidence is the printed area and moments (section 4).
2. Lip-tip round R0.3: printed on the page's slot detail.
3. Density: the catalogue prints none, so it is set per stated material (HFSR5: A6N01SS-T5), as the group of this page's own figures: 2.69 g/cm3 for A6N01SS-T5, back-solved from this material's printed mass and printed area (60A20, 45A20, 30A20, R404020: 2.685 to 2.693); left out: 404020, R2020 (declared area conflict). By it this shape weighs 0.402 kg/m against the printed 0.42.
4. Declared conflict, sectional area: vendor 153 mm2, ours 149.4 mm2, -2.32 %.
5. Declared conflict, mass: vendor 0.42 kg/m, ours 0.402 kg/m, -4.28 %.
6. Declared conflict, smaller second moment: vendor 5700 mm4, ours 5524 mm4, -3.08 %.
7. Declared conflict, larger second moment: vendor 5700 mm4, ours 5524 mm4, -3.08 %.
8. No single drawn value reconciles the vendor's printed figures: the five drawn-only dimensions of the cavity (the boss radius, the bore opening sides and the slot web positions) were each moved up to u = 0.165 mm and jointly; the area reaches 152.5 mm2 at best (band 152.5 to 153.5), and then the moments are 5546, 104 below their band (5650 to 5750); the closest compromise (all five at their bounds) leaves the moments 151 mm4 below it. The printed R15, the arc wall 1, O3.3 and the shared slot values are not moved. The printed mass 0.42 also disagrees with the page's own density group (153 x 2.69 = 0.412 kg/m).
9. SOURCE CONFLICT, area (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the printed area 153 mm2 (band 152.5 to 153.5) cannot be reached together with the printed moments Ix = Iy = 0.57 x 10^4 (band 5650 to 5750): our section gives 149.45 mm2 and 5524 mm4; the five drawn-only dimensions of the cavity (the boss radius, the bore opening sides and the slot webs positions) moved within u = 0.165 mm reach an area of 152.5 at best, and then the moments are 5546, 104 below their band, and the closest compromise (all five at their bounds) leaves the moments 151 mm4 below it. The printed R15, the printed 1 (arc wall), O3.3 and the shared slot values are not moved
10. SOURCE CONFLICT, mass (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the printed mass 0.42 kg/m does not agree with the printed area 153 mm2 at the density the other shapes of the page share (153 mm2 x 2.69 g/cm3 = 0.412 kg/m, which prints as 0.41): the range this row allows, 2.704 to 2.787 g/cm3, lies above the group range 2.682 to 2.698, so the printed figures of this row disagree with the page's other rows whatever our section is (ours: 149.45 mm2 x 2.69 = 0.402 kg/m)
11. SOURCE CONFLICT, moments (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): part of the area conflict: our section gives Ix = Iy = 5524 mm4, 3.1 % below the printed 0.57 x 10^4 (5700), outside the 1 % band; with all five drawn-only dimensions at their bounds the moments reach 5546 at most, still below the printed band (5650 to 5750)
12. Slot-floor centre groove: the page prints its depth (0.3) and its angle (120 degrees included) on the Slot Bottom Details, so the width at the floor (1.0392) is derived. The section drawings draw it 0.3 deep and 0.6 wide (90 degrees; 1.04 wide on the HFSR5-404020): the printed values are used (sources.toml row 6107).
13. Wrench access holes (S3 p.759) are valid alterations on the 5 series; the generator refuses them as not modelled here, so nothing checks a hole. End tapping is refused too: the page rings the O3.3 bore, but the tap size is on the alteration pages (P.2862), which are not available.
14. The catalogue prints no section modulus: the Z values above have nothing to be checked against.

## The generator's spec check on the inserted part (26 of 26 pass, 5 declared source conflicts)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S33 p.2689 |
| PASS | overall width (Y) | 20 | 20.0000 | +-0.005 | S33 p.2689 '20' |
| PASS | overall height (Z) | 20 | 20.0000 | +-0.005 | S33 p.2689 '20' |
| PASS | length (X) | 500 | 500.0000 | +-0.005 | S33 p.2689 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S33 p.2689 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S33 p.2689 '12' |
| PASS | lip thickness | 2 | 2.0000 | +-0.005 | S33 p.2689 '2' |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot depth, slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S33 p.2689 depth '6' |
| PASS | slot-floor centre groove: two flank planes in the first slot | 2 | 2 | - | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove depth | 0.3 | 0.3000 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove width | 1.039 | 1.0392 | +-0.005 | S33 p.2689 Slot Bottom Details '0.3', '120 deg' |
| PASS | cross-section area vs drawing | 149.4 | 149.4486 | +-0.149449 | S33 p.2689 drawing |
| CONFLICT | cross-section area vs published 153 | 153 | 149.4486 | +-0.5 | S33 p.2689 |
| CONFLICT | mass per metre vs published 0.42 kg/m (consistency) | 0.42 | 0.4020 | +-0.005 | S33 p.2689 |
| CONFLICT | moment of inertia (smaller) of the profile vs published | 5700 | 5524.2119 | +-50 | S33 p.2689 |
| CONFLICT | moment of inertia (larger) of the profile vs published | 5700 | 5524.2119 | +-50 | S33 p.2689 |
| PASS | series-common values: no two profiles of the series carry different values for a shared dimension | yes | yes | - | data/series-common.csv |
| CONFLICT | polar moment Ix + Iy vs published (SolidCraft inertia tensor) | 1.14e+04 | 10999.3264 | +-100 | S33 p.2689 |
| PASS | bore O3.3 at (0, 0) | yes | yes | - | S33 p.2689 |
| PASS | bores O3.3 (count) | 1 | 1 | - | S33 p.2689 |
| PASS | outer corners R1 (count): the printed 3-R1 | >=3 | 3 | - | S33 p.2689 |
| PASS | lip-tip and other rounds R0.3 (count; 4 are the slots' lip tips) | >=8 | 8 | - | S33 p.2689 drawing |
| PASS | arcs R0.5 of the outline and cavities (count) | >=4 | 4 | - | S33 p.2689 drawing |
| PASS | rounds R1 of the outline and cavities (count, as built) | >=3 | 3 | - | S33 p.2689 drawing |
| PASS | arcs R1.65 of the outline and cavities (count) | >=1 | 1 | - | S33 p.2689 drawing |
| PASS | arcs R3.5 of the outline and cavities (count) | >=2 | 2 | - | S33 p.2689 drawing |
| PASS | arcs R14 of the outline and cavities (count) | >=1 | 1 | - | S33 p.2689 drawing |
| PASS | arcs R15 of the outline and cavities (count) | >=1 | 1 | - | S33 p.2689 drawing |
| PASS | volume = area x L | 7.472e+04 | 74724.2873 | +-1 | derived |
| PASS | part number metadata | HFSR5-2020-500 | HFSR5-2020-500 | - | - |

## Pictures (ours only)

![proof-hfsr5-2020-500-section.png](shots/proof-hfsr5-2020-500-section.png)
![proof-hfsr5-2020-500-part.png](shots/proof-hfsr5-2020-500-part.png)
![proof-hfsr5-2020-500-end.png](shots/proof-hfsr5-2020-500-end.png)

`proof-hfsr5-2020-500-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
