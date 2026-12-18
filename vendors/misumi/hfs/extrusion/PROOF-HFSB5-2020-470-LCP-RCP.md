# Proof: HFSB5-2020-470-LCP-RCP

Generator `misumi.hfs.extrusion` 0.19.0, solidcraft-cli 0.67.1; the part is made by generator.insert of the design parametric/hfs-extrusion/, the way a user gets it.

Source: MISUMI FA catalog 2014, page 2-529: https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HFSB5-2020-470-LCP-RCP    # writes .proof/HFSB5-2020-470-LCP-RCP/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): Sectional area, mm2; cross-section area vs published 183. Listed differences and gaps: 9.

## Outline against the drawing

Ours to source: max 0.100 mm. Catalog lines not modeled: max 0.110 mm (source to ours; 14874 samples). Source to ours: 95 % within 0.072 mm, mean 0.0081 mm. The drawing's line is 0.30 mm wide; every point of ours must be within that width of the source.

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
| Center bore diameter | 1 | 4.2 | 4.199 | 4.2 | +0.000 | 0.005 | match | - |
| Outer corner radius (count in ours: 4) | 1 | 1 | 1 | 1 | +0.000 | 0.005 | match | - |
| Lip-tip round (R0.3 arcs in ours: 8) | 2 | - | 0.3 | 0.3 | +0.000 | 0.05 | match | drawn as an arc here, not sized; R0.3 printed in S5 p.756 |
| Cavity wall end / 45 degree flank start (from the face) | 2 | - | 2.94 | 2.94 | +0.000 | 0.05 | match | the series value 2.94 of data/series-common.csv (one value for every profile, RULING E; read from the drawings to 0.01 mm when the generator was written; this drawing reads 2.940) |
| Slot floor half width | 2 | - | 2.939 | 2.94 | +0.001 | 0.05 | match | the series value 2.94 of data/series-common.csv (one value for every profile, RULING E; read from the drawings to 0.01 mm when the generator was written; this drawing reads 2.939) |
| Slot-floor center groove depth | 1 | 0.3 | 0.3 | 0.3 | -0.000 | 0.02 | match | printed on the Slot Bottom Details (S32 p.2686): 0.3 |
| Slot-floor center groove width at the floor (from the printed 120 degrees) | 1 | 1.0392 | 0.6 | 1.0392 | +0.000 | 0.02 | match | 2 x 0.3 x tan 60 from the printed depth and angle; the section drawing itself draws it 0.6 wide (90 degrees): see the notes |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Sectional area, mm2 | 183 | 181.964 | -0.57 % | ±0.3 % | **CONFLICT** | exact integral over the built end face; the table prints 3 figures SOURCE CONFLICT: the printed area 183 mm2 is not met by the section the printed dimensions give: ours is 181.96 mm2 (-1.04; the band's lower edge is 182.45, the printed rounding's 182.5). Every dimension of this section is printed (mouth 6, lip 2, cavity 12, depth 6, core 8, O4.2, 4-R1, the groove 0.3 / 120 degrees of p.2686) or a series value in data/series-common.csv (the slot floor d0 = floor half width 2.94, read to 0.01 on all seven drawings and 2.939 on this one; tip round R0.3); the 2020 has no dimension of its own that is only drawn. No shared value can move for one profile alone (RULING E 2) and no joint value exists: this area needs the floor half width at or below 2.920, while the 2060 and 2080 need 2.932 and 2.935 or more to stay in their bands (the 2040: 2.900 to 2.952), so the 2020 pulls one way and the 2060 and 2080 the other, which by RULING E 3 says the error is not in the floor. Its moments agree with the printed ones (7419 against 7420, inside the +-5 rounding) and so do its printed dimensions: as for the 4040, the printed dimensions and moments agree and the printed area does not. This is not the 4040's moments argument (that one rests on all material lying 11 mm or more from the center; here 1.04 mm2 could sit near the center without moving the moments beyond their rounding): the declaration rests on the printed dimensions plus the shared series values, on the moments agreeing, on there being no 2020-specific drawn dimension, and on there being no joint value of the floor. Systematic-cause test (ours minus printed area in mm2, in the order 2020 2040 4040 2060 2080 4060 4080): the old 90 degree groove -0.77 -0.13 +5.33 +1.52 +2.16 -4.48 +4.58; no groove -0.41 +0.41 +6.05 +2.24 +3.06 -3.58 +5.66; no lip-tip rounds -0.88 -0.29 +5.11 +1.30 +1.89 -4.75 +4.25; sharp outer corners -0.18 +0.34 +5.66 +1.85 +2.36 -4.28 +4.65; bores counted solid +12.8 to +59.2 (the 4040's bores belong to its cavity loop); slot depth 6.2 -6.1 to -16.4. The gaps have both signs and every candidate moves all seven the same way, so no single cause explains them. |
| Second moment, smaller, mm4 | 7420 | 7418.731 | -0.02 % | ±1 % | match | exact integral about the centroid; printed to 3 figures (+-5) |
| Second moment, larger, mm4 | 7420 | 7418.731 | -0.02 % | ±1 % | match | exact integral about the centroid; printed to 3 figures (+-5) |

Section of the inserted part: area 181.964 mm², Iu 7418.7 mm⁴, Iv 7418.7 mm⁴ (exact integrals over 56 lines and 13 arcs of the end face).

## Differences and gaps (none hidden)

1. Cavity wall end (2.94) and slot floor half width (2.94) are not printed and are one value (the 45 degree flank closes on the printed cavity 12 and depth 6). They are the series value of data/series-common.csv (RULING E): one value for all seven profiles, read from their drawings to 0.01 mm (this drawing reads 2.939) when the generator was written, so matching it again is not independent evidence. No profile may move it alone: the 2020 once did (a RULING D back-solve to 2.90, removed). The area band shows why no value fits all: the floor half width that keeps each profile's area inside its band (0.3 %, never below 0.5 mm2) is 2020 2.876 to 2.920; 2040 2.900 to 2.952; 4040 3.011 to 3.069; 2060 2.932 to 2.989; 2080 2.935 to 2.994; 4060 2.700 to 2.821; 4080 2.992 to 3.099; 2525 none; 2550 2.900 to 2.981; 60A20 none; 45A20 none; 30A20 none; 404020 none; R404020 none; R2020 none; 3030 none; 3060 none; 3090 none; 30120 none; 6060 none; 6090 none; 60120 none; 5050 none; 50100 none; 100100 none; 606030 none; 84040 none; 84080 none; 88080 none; 840160 none; 880160 none; 8808040 none; E30300 none; P2020 none; P4020 none; P2040 none; P2525 none; P5025 none; P2550 none; P6020 none; P2060 none; P8020 none; P2080 none; P4040 none; P6040 none; P4060 none; P8040 none; P4080 none; P404020 none. The 2020 needs at most 2.920, the 2060 and 2080 at least 2.932 and 2.935: they pull in opposite directions, so by RULING E 3 the error is not in the floor.
2. Lip-tip round R0.3: not sized on this page; R0.3 is printed on a 5 series section in S5 p.756 (sources.toml row 13).
3. Density: the catalog prints none (searched: the extrusion pages, technical pages 2-753 to 2-761, selection pages 2-513 to 2-525, the metal table), so it is set per stated material (HFSB5: A6N01SS-T5): 2.704 g/cm3 for A6N01SS-T5, back-solved from this material's printed mass and printed area (2040, 3030, 3060, 30120, 6060, 60120, 5050, 50100: 2.702 to 2.705; the midpoint rounded to the fewest decimals that keep it inside the range); left out: 2020, 4040, 3090, 6090, 100100, 606030, 84040, 84080, 88080, 840160, 880160, 8808040, E30300 (declared area conflict). It comes from the printed masses and areas, so the mass per meter is a check of our area against the printed area, not independent evidence, and is not in section 4: by it, this profile weighs 0.492 kg/m against the printed 0.5.
4. Slot-floor center groove: this 2014 page prints no angle, but the 2019 (US) p.2686 Slot Bottom Details (S32 p.2686, "Common to All Series", same table values) print the depth (0.3) and the angle (120 degrees included), so the width at the floor (1.0392) is derived and the groove is tier 1. The section drawing on this page draws it 0.3 deep and 0.6 wide (90 degrees; the drawing column above): 0.22 mm per side, 0.7 line widths of this drawing (0.30 mm), so the outline distance can hardly tell the two apart. The printed values are used (a printed number beats a measured one; sources.toml row 1906). Over the 4 slots it removes 0.62 mm2 of section (0.36 mm2 for the 0.6 wide groove).
5. Area: ours 181.96 mm2 against the printed 183 (the table prints a whole number, so 182.5 to 183.5): -1.04 mm2, -0.57 %. That is outside the printed rounding and OUTSIDE the checker's 0.3 % band (0.55 mm2), the band used for every printed area here. Without the groove the section would be 182.59 mm2, nearer to the printed value.
6. SOURCE CONFLICT (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the catalog's printed area 183 mm2 is not met by the section of the printed dimensions and the series values: ours is 181.96 mm2 (exact: 181.96), -1.04 against the printed value (the printed rounding is 182.5 to 183.5, the checker's band 182.45 to 183.55). The declaration: the printed area 183 mm2 is not met by the section the printed dimensions give: ours is 181.96 mm2 (-1.04; the band's lower edge is 182.45, the printed rounding's 182.5). Every dimension of this section is printed (mouth 6, lip 2, cavity 12, depth 6, core 8, O4.2, 4-R1, the groove 0.3 / 120 degrees of p.2686) or a series value in data/series-common.csv (the slot floor d0 = floor half width 2.94, read to 0.01 on all seven drawings and 2.939 on this one; tip round R0.3); the 2020 has no dimension of its own that is only drawn. No shared value can move for one profile alone (RULING E 2) and no joint value exists: this area needs the floor half width at or below 2.920, while the 2060 and 2080 need 2.932 and 2.935 or more to stay in their bands (the 2040: 2.900 to 2.952), so the 2020 pulls one way and the 2060 and 2080 the other, which by RULING E 3 says the error is not in the floor. Its moments agree with the printed ones (7419 against 7420, inside the +-5 rounding) and so do its printed dimensions: as for the 4040, the printed dimensions and moments agree and the printed area does not. This is not the 4040's moments argument (that one rests on all material lying 11 mm or more from the center; here 1.04 mm2 could sit near the center without moving the moments beyond their rounding): the declaration rests on the printed dimensions plus the shared series values, on the moments agreeing, on there being no 2020-specific drawn dimension, and on there being no joint value of the floor. Systematic-cause test (ours minus printed area in mm2, in the order 2020 2040 4040 2060 2080 4060 4080): the old 90 degree groove -0.77 -0.13 +5.33 +1.52 +2.16 -4.48 +4.58; no groove -0.41 +0.41 +6.05 +2.24 +3.06 -3.58 +5.66; no lip-tip rounds -0.88 -0.29 +5.11 +1.30 +1.89 -4.75 +4.25; sharp outer corners -0.18 +0.34 +5.66 +1.85 +2.36 -4.28 +4.65; bores counted solid +12.8 to +59.2 (the 4040's bores belong to its cavity loop); slot depth 6.2 -6.1 to -16.4. The gaps have both signs and every candidate moves all seven the same way, so no single cause explains them.
7. What this declaration rests on, said plainly: the printed dimensions plus the shared series values give 181.96 mm2; the moments agree with the printed ones (7419 against 7420, inside the printed rounding +-5); this profile has no drawn dimension of its own to fit; and no joint value of the slot floor serves it and the 2060 and 2080 (above). The 4040's argument, that all material lies too far from the center for the moments to allow the missing area, does not hold here: 1.04 mm2 could be added near the center without moving the moments beyond their rounding, so the printed area and the printed moments are not shown to contradict each other. What is shown is that this section, built from what the page prints and what the series shares, is 1.04 mm2 short of the printed area, that no single value reached by fitting (a floor, the groove, the rounds, the corners) closes it for all seven profiles, and that the shared floor is not the 2020's to move. Systematic-cause test: ours minus printed area (mm2) for 2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525, 2550, 60A20, 45A20, 30A20, 404020, R404020, R2020, 3030, 3060, 3090, 30120, 6060, 6090, 60120, 5050, 50100, 100100, 606030, 84040, 84080, 88080, 840160, 880160, 8808040, E30300, P2020, P4020, P2040, P2525, P5025, P2550, P6020, P2060, P8020, P2080, P4040, P6040, P4060, P8040, P4080, P404020 under each candidate cause: the old 90 degree groove (0.3 x 0.6) -0.77 -0.13 +5.33 +1.52 +2.16 -4.48 +4.58 -16.87 +0.39 +1.47 +2.83 +2.56 +13.52 +7.76 -3.30 +85.54 +85.88 +111.04 +122.30 +85.69 +117.46 +154.19 +111.99 +232.88 +86.59 +162.58 +216.29 +325.16 +439.42 +540.89 +650.03 +424.51 +127.18 +171.81 +302.33 +313.45 +288.71 +473.85 +488.97 +432.85 +455.10 +563.38 +596.74 +455.79 +627.86 +638.98 +954.80 +977.04 +426.54; no groove -0.41 +0.41 +6.05 +2.24 +3.06 -3.58 +5.66 -16.51 +0.93 +1.47 +2.83 +2.56 +13.52 +7.76 -3.30 +85.54 +85.88 +111.04 +122.30 +85.69 +117.46 +154.19 +111.99 +232.88 +86.59 +162.58 +216.29 +325.16 +439.42 +540.89 +650.03 +424.51 +127.18 +172.17 +302.87 +313.99 +289.07 +474.39 +489.51 +433.57 +455.82 +564.28 +597.64 +456.51 +628.76 +639.88 +955.88 +978.12 +426.54; no lip-tip rounds -0.88 -0.29 +5.11 +1.30 +1.89 -4.75 +4.25 -16.98 +0.23 +1.47 +2.83 +2.56 +13.52 +7.76 -3.30 +85.54 +85.88 +111.04 +122.30 +85.69 +117.46 +154.19 +111.99 +232.88 +86.59 +162.58 +216.29 +325.16 +439.42 +540.89 +650.03 +424.51 +127.18 +171.62 +302.01 +313.21 +288.52 +473.53 +488.73 +432.40 +454.80 +562.79 +596.39 +455.42 +627.36 +638.56 +954.16 +976.56 +426.54; sharp outer corners -0.18 +0.34 +5.66 +1.85 +2.36 -4.28 +4.65 -16.28 +0.85 +1.47 +2.83 +2.56 +13.52 +7.76 -3.30 +85.54 +85.88 +111.04 +122.30 +85.69 +117.46 +154.19 +111.99 +232.88 +86.59 +162.58 +216.29 +325.16 +439.42 +540.89 +650.03 +424.51 +127.18 +171.70 +302.09 +313.21 +288.60 +473.61 +488.73 +432.48 +454.73 +562.87 +596.24 +455.42 +627.36 +638.48 +954.16 +976.40 +426.54; bores counted solid -3.3 to +1031.7 (the four-bore 4040's bores belong to its cavity loop); slot depth 6.2 +966.3 to -24.3. With none of them do the seven agree, the gaps have both signs and each candidate moves all seven the same way, so no single cause (a shared drawing error, the groove, the rounds) explains them. At the shared values: -1.04 -0.52 +4.80 +0.99 +1.50 -5.13 +3.79 -17.14 -0.00 +1.47 +2.83 +2.56 +13.52 +7.76 -3.30 +85.54 +85.88 +111.04 +122.30 +85.69 +117.46 +154.19 +111.99 +232.88 +86.59 +162.58 +216.29 +325.16 +439.42 +540.89 +650.03 +424.51 +127.18 +171.55 +301.94 +313.06 +288.45 +473.45 +488.58 +432.33 +454.57 +562.72 +596.09 +455.26 +627.20 +638.33 +954.00 +976.25 +426.54.
8. This profile is left out of the density back-solve (data/materials.csv): its printed area is declared in conflict, so it cannot say anything about the density.
9. The catalog prints no section modulus: the Z values above have nothing to be checked against.

## The generator's spec check on the inserted part (37 of 37 pass, 1 declared source conflicts)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S1 p.529 |
| PASS | overall width (Y) | 20 | 20.0000 | +-0.005 | S1 p.529 '20' |
| PASS | overall height (Z) | 20 | 20.0000 | +-0.005 | S1 p.529 '20' |
| PASS | length (X) | 470 | 470.0000 | +-0.005 | S1 p.529 L range |
| PASS | slot mouth width | 6 | 6.0000 | +-0.005 | S1 p.529 '6' |
| PASS | slot cavity width | 12 | 12.0000 | +-0.005 | S1 p.529 '12' |
| PASS | lip thickness | 2 | 2.0000 | +-0.005 | S1 p.529 '2' |
| PASS | core width (slot floor to floor) | 8 | 8.0000 | +-0.005 | S1 p.529 core |
| PASS | slot depth, R slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S1 p.529 depth '6' |
| PASS | slot depth (outer face to floor) | 6 | 6.0000 | +-0.005 | S1 p.529 depth '6' |
| PASS | slot depth, L slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S1 p.529 depth '6' |
| PASS | slot depth, B slot 1 (outer face to floor) | 6 | 6.0000 | +-0.005 | S1 p.529 depth '6' |
| PASS | slot-floor center groove: two flank planes in the top slot | 2 | 2 | - | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor center groove depth | 0.3 | 0.3000 | +-0.005 | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | slot-floor center groove width | 1.039 | 1.0392 | +-0.005 | S32 p.2686 Slot Bottom Details '0.3', '120 deg' |
| PASS | cross-section area vs drawing | 182 | 181.9635 | +-0.181964 | S1 p.529 drawing |
| CONFLICT | cross-section area vs published 183 | 183 | 181.9635 | +-0.549 | S22 p.529 |
| PASS | mass per meter vs published 0.5 kg/m (consistency) | 0.5 | 0.4920 | +-0.05 | S22 p.529 |
| PASS | moment of inertia (smaller), catalog section integration vs published (not a part measurement) | 7420 | 7418.7626 | +-74.2 | S22 p.529 |
| PASS | moment of inertia (larger), catalog section integration vs published (not a part measurement) | 7420 | 7418.7626 | +-74.2 | S22 p.529 |
| PASS | catalog data consistency: no two profiles of the series carry different values for a shared dimension | yes | yes | - | data/series-common.csv |
| PASS | bore O4.2 at (0, 0) | yes | yes | - | S1 p.529 |
| PASS | bores O4.2 (count) | 1 | 1 | - | S1 p.529 |
| PASS | outer corners R1 (count) | 4 | 4 | - | S1 p.529 |
| PASS | lip-tip rounds R0.3 (count) | >=8 | 24 | - | S1 p.529 drawing |
| PASS | wrench L horizontal: diameter | 7.35 | 7.3500 | +-0.001 | S3 p.759 'd' |
| PASS | wrench L horizontal: hole count | 1 | 1 | - | S3 p.759 rows |
| PASS | wrench L horizontal: hole 1 position | 10 | 10.0000 | +-0.005 | S3 p.759 H/J/K from the end |
| PASS | wrench L vertical: diameter | 7.35 | 7.3500 | +-0.001 | S3 p.759 'd' |
| PASS | wrench L vertical: hole count | 1 | 1 | - | S3 p.759 rows |
| PASS | wrench L vertical: hole 1 position | 10 | 10.0000 | +-0.005 | S3 p.759 H/J/K from the end |
| PASS | wrench R horizontal: diameter | 7.35 | 7.3500 | +-0.001 | S3 p.759 'd' |
| PASS | wrench R horizontal: hole count | 1 | 1 | - | S3 p.759 rows |
| PASS | wrench R horizontal: hole 1 position | 460 | 460.0000 | +-0.005 | S3 p.759 H/J/K from the end |
| PASS | wrench R vertical: diameter | 7.35 | 7.3500 | +-0.001 | S3 p.759 'd' |
| PASS | wrench R vertical: hole count | 1 | 1 | - | S3 p.759 rows |
| PASS | wrench R vertical: hole 1 position | 460 | 460.0000 | +-0.005 | S3 p.759 H/J/K from the end |
| PASS | part number metadata | HFSB5-2020-470-LCP-RCP | HFSB5-2020-470-LCP-RCP | - | - |

## Pictures (ours only)

![proof-hfsb5-2020-470-lcp-rcp-section.png](shots/proof-hfsb5-2020-470-lcp-rcp-section.png)
![proof-hfsb5-2020-470-lcp-rcp-part.png](shots/proof-hfsb5-2020-470-lcp-rcp-part.png)
![proof-hfsb5-2020-470-lcp-rcp-end.png](shots/proof-hfsb5-2020-470-lcp-rcp-end.png)

`proof-hfsb5-2020-470-lcp-rcp-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
