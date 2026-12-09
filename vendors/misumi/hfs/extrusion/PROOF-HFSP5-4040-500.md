# Proof: HFSP5-4040-500

Generator `misumi.hfs.extrusion` 0.12.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hfs-extrusion/, the way a user gets it.

Source: MISUMI FA catalogue 2019 (US), page 2690 (PDF, the left-hand page of the two-page spread 2690 / 2691) for the HFSP5 (T, A, the milled lip); the overlay is the drawing of the HFS5 4040 on MISUMI FA catalogue 2014, page 2-530 (PDF, the two-page spread 2-529 / 2-530): https://us.misumi-ec.com/pdf/fa/2019/2019_US_2690.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFSP5-4040-500    # writes .proof/HFSP5-4040-500/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Consistency, not independent: HFS5 4040 printed area less the removed strip, mm2. Listed differences and gaps: 5.

## Outline against the drawing

Over 45627 points of the drawing's outline: max 0.162 mm to ours, 95 % within 0.087 mm, mean 0.0193 mm, leaving out 30 listed place(s); ours to the drawing: max 0.400 mm. The drawing's line is 0.36 mm wide.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| T: overall size across the two milled faces | 1 | 39.2 | - | 39.2 | +0.000 | 0.005 | match | printed in the table of S35 p.2690 (T +-0.05; the note on the slot detail says +-0.1, the table value is used, sources.toml row 8006); along the model's Z. The drawing has no scale |
| A: the overall size the other way | 1 | 40 | - | 40 | +0.000 | 0.005 | match | printed in the table of S35 p.2690; the milled faces do not change it |
| Milled depth, each face (derived: base size less T, over two) | 2 | - | - | 0.4 |  | 0.005 |  | NOT printed: derived from the printed T and the base section's printed 40 ((size - T) / 2 = 0.4); the one value mill_d of data/series-common.csv, the same on every size (sources.toml row 8004) |
| Lip thickness on a milled face (outer face to the slot's roof) | 1 | 1.6 | - | 1.6 | +0.000 | 0.005 | match | printed 1.6 on the slot detail of S35 p.2690 (the base lip 2 less the milled 0.4; the page prints 1.6, the base page prints the 2) |
| Slot mouth | 1 | 6 | - | 6 | +0.000 | 0.005 | match | the HFS5 section's slot, not printed again on the HFSP5 page |
| Slot cavity width | 1 | 12 | - | 12 | +0.000 | 0.005 | match | the HFS5 section's slot |
| Slot depth, milled face to floor (derived: base depth less the milled depth) | 2 | 5.6 | - | 5.6 | +0.000 | 0.005 | match | derived from the printed 6 and the derived 0.4 |
| Bore diameter | 1 | 4.2 | - | 4.2 | +0.000 | 0.005 | match | the HFS5 section's bore (its page) |
| Outer corner rounds R1 still present (arcs of that radius in ours: 4; the milling cuts them through, 0.4 < 1) | 1 | 1 | - | 1 | +0.000 | 0.005 | match | the HFS5 section's printed 4-R1; the milled faces cut each of the four through, the arc stays |
| Lip-tip rounds R0.3 on the unmilled faces (arcs in ours: 16) | 2 | - | - | 0.3 |  | 0.05 |  | R0.3 of the HFS5 section on the 4 slot(s) of the faces that are not milled; the 4 slot(s) on the milled faces have lost theirs (0.4 > 0.3): that row is dropped |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Consistency, not independent: HFS5 4040 printed area less the removed strip, mm2 | 450.46 | 455.264 | +1.07 % | ±0.3 % | **CONFLICT** | p.2690 prints no area, mass or moment. This is the base section's printed 472 (S1/S31/S33 table) less 21.540 mm2 that our exact clip of its outline removes with the two milled faces: it checks the built end face, not the catalogue. SOURCE CONFLICT: the printed area 472 mm2 cannot be reached with the printed dimensions and the printed moments: all material lies at least 11.08 mm from the centre, so taking out the 4.30 mm2 or more that 472 needs lowers Ix + Iy by at least 4.30 x 11.08^2 = 528 mm4, while ours (Ix + Iy 177664) is already 36 below the lowest sum the printed 8.89 x 10^4 each allow (177700), so it may not drop at all. Ours follows the drawing (mean outline distance 0.016 mm); its moments are declared below |

Section of the inserted part: area 455.264 mm², Iu 80389.4 mm⁴, Iv 85846.1 mm⁴ (exact integrals over 144 lines and 32 arcs of the end face).

## Differences and gaps (none hidden)

1. Section 4 has no independent evidence: S35 p.2690 prints no sectional area, mass or moment of the HFSP5. It prints T and A of each size (T +-0.05 in the table, +-0.1 in the note: the table is used), the milled lip 1.6 of the slot detail, the length range 100 to 3000 mm, and the alterations. The one area row is the HFS5 4040 section's printed 472 mm2 less the 21.540 mm2 our clip removes, marked not independent.
2. Milled depth 0.4 per face: not printed. It is (size - T) / 2 on every size, and the base lip 2 less the printed 1.6 gives the same; one value for the series (data/series-common.csv mill_d, RULING E), never tuned. Everything else is the HFS5 section's own, at its shared values: the page says so ("for detailed dimensions and shapes except the slots on the milled surface, A and T, refer to the drawing of the product without P").
3. The milling cuts the outline of the HFS5 section with two planes 0.4 inside its faces: the R1 corner rounds are cut through, the R0.3 lip-tip rounds of the slots on a milled face are gone (0.4 > 0.3), and nothing else reaches the strips (src/profiles.py inner_clear). The page marks the milled faces in blue; the cut ends are not anodized.
4. Orientation: the page draws every type with T on the vertical and A on the horizontal, so T lies along the model's Z for all of them on the page. Our section keeps its HFS5 section's axes: the sizes on the page's horizontal list (4020, 5025, 6020, 8020, 6040, 8040) have T along the model's Y here (data/milled.csv axis Y), a quarter turn from the page's drawing. Both lie in the same section; the page prints no direction for a part in space (sources.toml row 8009).
5. Drawing: the page's own drawings are schematic (no scale is printed, the drawn proportions differ from the printed A : T, and the square type is the one-slot 2020 drawn for every square size), so they are read for the layout only. The overlay is the HFS5 4040 drawing instead, with the two milled faces left out of the summary as listed places (the figure in brackets is the whole outline): that drawing is of the unmilled section, so the milled faces differ from it by 0.4 mm by construction.

## The generator's spec check on the inserted part (39 of 39 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S35 p.2690 |
| PASS | overall T (across the milled faces) | 39.2 | 39.2000 | +-0.005 | S35 p.2690 'T 39.2' |
| PASS | overall A (the other way) | 40 | 40.0000 | +-0.005 | S35 p.2690 'A 40' |
| PASS | overall width (Y) | 40 | 40.0000 | +-0.005 | S35 p.2690 '40' |
| PASS | overall height (Z) | 39.2 | 39.2000 | +-0.005 | S35 p.2690 '39.2' |
| PASS | length (X) | 500 | 500.0000 | +-0.005 | S35 p.2690 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S35 p.2690 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S35 p.2690 '12' |
| PASS | lip thickness | 1.6 | 1.6000 | +-0.005 | S35 p.2690 '2' less the milled 0.4 |
| PASS | distance between opposite slot floors (T to B) | 28 | 28.0000 | +-0.005 | S35 p.2690 derived: height less two slot depths |
| PASS | core (slot floor to central cavity wall) | 8 | 8.0000 | +-0.005 | S35 p.2690 core '8' |
| PASS | central cavity width (wall to wall) | 12 | 12.0000 | +-0.005 | S35 p.2690 '12' |
| PASS | lip over the arm tip (outer face to cavity roof) | 1.6 | 1.6000 | +-0.005 | S35 p.2690 '2' less the milled 0.4 |
| PASS | web between a slot flank and the cavity flank | 1.5 | 1.5000 | +-0.005 | S35 p.2690 '1.5' |
| PASS | central cavity arm width (tip, wall to wall) | 4 | 4.0000 | +-0.005 | S35 p.2690 drawing, measured from the drawing, not printed |
| PASS | slot depth, R slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, R slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, T slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, L slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, L slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, B slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot depth, B slot 2 (outer face to floor) | 6 | 6.0000 | +-0.005 | S35 p.2690 depth '6' |
| PASS | slot-floor centre groove: two flank planes in the top slot | 2 | 2 | - | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove depth | 0.3 | 0.3000 | +-0.005 | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor centre groove width | 1.039 | 1.0392 | +-0.005 | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | cross-section area vs drawing | 455.3 | 455.2645 | +-0.455264 | S35 p.2690 drawing |
| PASS | series-common values: no two profiles of the series carry different values for a shared dimension | yes | yes | - | data/series-common.csv |
| PASS | polar moment Ix + Iy vs the exact clip of the section (SolidCraft inertia tensor) | 1.662e+05 | 166099.4482 | +-1662.36 | S35 p.2690 drawing |
| PASS | bore O4.2 at (10, 10) | yes | yes | - | S35 p.2690 |
| PASS | bore O4.2 at (10, -10) | yes | yes | - | S35 p.2690 |
| PASS | bore O4.2 at (-10, 10) | yes | yes | - | S35 p.2690 |
| PASS | bore O4.2 at (-10, -10) | yes | yes | - | S35 p.2690 |
| PASS | bores O4.2 (count) | 4 | 4 | - | S35 p.2690 |
| PASS | outer corners R1 (count) | 4 | 4 | - | S35 p.2690 |
| PASS | lip-tip rounds R0.3 (count) | >=16 | 16 | - | S35 p.2690 drawing |
| PASS | opening rounds R0.5 (count) | >=8 | 8 | - | S35 p.2690 drawing |
| PASS | volume = area x L | 2.276e+05 | 227632.2290 | +-1 | derived |
| PASS | part number metadata | HFSP5-4040-500 | HFSP5-4040-500 | - | - |

## Pictures (ours only)

![proof-hfsp5-4040-500-section.png](shots/proof-hfsp5-4040-500-section.png)
![proof-hfsp5-4040-500-part.png](shots/proof-hfsp5-4040-500-part.png)
![proof-hfsp5-4040-500-end.png](shots/proof-hfsp5-4040-500-end.png)

`proof-hfsp5-4040-500-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
