# Proof: QWH27CA2R460Z0P

Generator `hiwin.qw.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qw-assembly/, the way a user gets it.

Source: HIWIN G99TE24-2410 (2024), printed p.129.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QWH27CA2R460Z0P    # writes .proof/QWH27CA2R460Z0P/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): rail: rail mass kg/m; rail: support r1_max; rail: support E1; block 1: block_kg; block 1: support r2_max; block 1: support E2; block 1: oring_do; block 1: oring_width; block 1: Tmax; block 1: t1; block 1: t2; block 1: maximum protection projection length; block 2: block_kg; block 2: support r2_max; block 2: support E2; block 2: oring_do; block 2: oring_width; block 2: Tmax; block 2: t1; block 2: t2; block 2: maximum protection projection length. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 0.277 mm. Catalog lines not modeled: max 15.000 mm (source to ours; 91053 samples). Source to ours: 95 % within 5.258 mm, mean 2.1229 mm. The drawing's line is 0.29 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| W, mm | 62 | 62 | +0.00 % | ±0.00806 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.129 |
| H, mm | 27 | 27 | +0.00 % | ±0.0185 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.129 |

Section of the inserted part: area 947.347 mm², Iu 385209.3 mm⁴, Iv 34226.9 mm⁴ (exact integrals over 36 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. End-view x/y scale ratio: 0.999974; isotropic scale retained.
2. Half-stroke uncertainty at this size: +/-0.145132 mm.
3. Runtime limitation: the proof build records edges of only the first body, and the section engine requires edges on the selected plane. The selected plane is the actual end face. These hooks do not establish a combined assembly section. The artwork vectors and raster are mapped from (X, Z) to the Y-plane axes (Z, X). Body selection must be resolved and end-face edges validated in CI before these diagnostic overlays can be used as proof.
4. Printed W and H set the two axis scales; they are not independent drawing checks.
5. The end view shows end caps, hidden lines and fittings; the plane at the first end face selects existing boundary edges rather than requesting an unsupported interior slice. Projected fittings and hidden lines are not section boundaries. Block and rail sections were read from these views, so agreement is not an independent confirmation.
6. H35 uses the 27 artwork and W21 and W27 the 35 artwork, scaled between printed dimensions.
7. No density or material composition is cited; printed masses remain GAPs, with no pass credit.

## The generator's spec check on the inserted part (277 of 277 pass, 21 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | assembly block count | 2 | 2 | - | S120 p.120 |
| PASS | rail: one closed rail | 1 | 1 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WR | 42 | 42.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail length | 460 | 460.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: HR | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail center X | 0 | 0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail base Z | 0 | -0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: mounting position count (2 x n) | 16 | 16 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 1 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 1 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 1 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 1 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 2 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 2 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 from end | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 2 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 from end | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 2 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 3 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 3 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 from end | 140 | 140.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 3 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 from end | 140 | 140.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 3 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 4 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 4 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 from end | 200 | 200.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 4 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 from end | 200 | 200.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 4 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 5 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 5 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 5 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 5 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 6 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 6 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 from end | 320 | 320.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 6 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 from end | 320 | 320.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 6 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 7 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 7 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 from end | 380 | 380.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 7 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 from end | 380 | 380.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 7 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 8 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 8 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 from end | 440 | 440.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 8 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 center X | -12 | -12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 from end | 440 | 440.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 8 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 9 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 9 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 9 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 9 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 10 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 10 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 from end | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 10 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 from end | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 10 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 11 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 11 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 from end | 140 | 140.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 11 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 from end | 140 | 140.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 11 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 12 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 12 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 from end | 200 | 200.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 12 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 from end | 200 | 200.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 12 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 13 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 13 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 13 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 13 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 14 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 14 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 from end | 320 | 320.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 14 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 from end | 320 | 320.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 14 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 15 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 15 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 from end | 380 | 380.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 15 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 from end | 380 | 380.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 15 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 16 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 16 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 from end | 440 | 440.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 16 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 center X | 12 | 12.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 from end | 440 | 440.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 16 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 1 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 2 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 3 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 4 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 5 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 6 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 7 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 8 | 24 | 24.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 1 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 2 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 3 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 4 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 5 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 6 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 7 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 start | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 finish | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 1 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 2 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 3 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 4 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 5 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 6 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 7 | 60 | 60.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 start | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 finish | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: rail mass kg/m | 4.7 | - | - | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: support r1_max | 0.5 | - | - | S127 p.127 |
| GAP | rail: support E1 | 2.5 | - | - | S127 p.127 |
| PASS | block 1: one closed block | 1 | 1 | - | S129 p.129 |
| PASS | block 1: W | 62 | 62.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: L | 73.2 | 73.2000 | +-0.005 | S129 p.129 |
| PASS | block 1: H | 27 | 27.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H1 | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: L1 | 56.6 | 56.6000 | +-0.005 | S129 p.129 |
| PASS | block 1: nominal mounting hole count | 6 | 6 | - | S129 p.129 |
| PASS | block 1: M nominal diameter 1 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 1 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 3 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 3 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 4 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 4 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 5 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 5 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 6 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 6 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: T side left | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: T side right | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B row 1 | 46 | 46.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 left row 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 right row 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 1.2 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 1.3 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B row 2 | 46 | 46.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 left row 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 right row 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 2.2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 2.3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 1 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 1 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 2 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 3 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting pattern centered on block | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: middle mounting column X | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: side screw axis count | 2 | 2 | - | S129 p.129 |
| PASS | block 1: H3 end 1 | 5 | 5.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: K2 end 1 | 3.15 | 3.1500 | +-0.005 | S129 p.129 |
| PASS | block 1: H3 end 2 | 5 | 5.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: K2 end 2 | 3.15 | 3.1500 | +-0.005 | S129 p.129 |
| PASS | block 1: top port count | 2 | 2 | - | S129 p.129 |
| PASS | block 1: K1 end 1 | 15.45 | 15.4500 | +-0.005 | S129 p.129 |
| PASS | block 1: K1 end 2 | 15.45 | 15.4500 | +-0.005 | S129 p.129 |
| PASS | block 1: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 1: grease fitting center X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: grease fitting end contact | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: G | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| GAP | block 1: block_kg | .35 | - | - | S129 p.129 |
| GAP | block 1: support r2_max | 0.4 | - | - | S127 p.127 |
| GAP | block 1: support E2 | 7 | - | - | S127 p.127 |
| GAP | block 1: oring_do | 2.5 | - | - | S124 p.124 |
| GAP | block 1: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 1: Tmax | 5.7 | - | - | S124 p.124 |
| GAP | block 1: t1 | 2 | - | - | S125 p.125 |
| GAP | block 1: t2 | 1 | - | - | S125 p.125 |
| GAP | block 1: maximum protection projection length | 77.2 | - | - | S126 p.126 |
| PASS | block 1: H above rail base | 27 | 27.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H1 above rail base | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: N left | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: N right | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: within the rail length | yes | yes | - | S120 p.120 |
| PASS | block 2: one closed block | 1 | 1 | - | S129 p.129 |
| PASS | block 2: W | 62 | 62.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: L | 73.2 | 73.2000 | +-0.005 | S129 p.129 |
| PASS | block 2: H | 27 | 27.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H1 | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: L1 | 56.6 | 56.6000 | +-0.005 | S129 p.129 |
| PASS | block 2: nominal mounting hole count | 6 | 6 | - | S129 p.129 |
| PASS | block 2: M nominal diameter 1 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 1 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 3 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 3 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 4 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 4 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 5 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 5 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 6 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 6 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: T side left | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: T side right | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B row 1 | 46 | 46.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 left row 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 right row 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 1.2 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 1.3 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B row 2 | 46 | 46.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 left row 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 right row 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 2.2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 2.3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 1 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 1 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 2 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 3 | 32 | 32.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting pattern centered on block | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: middle mounting column X | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: side screw axis count | 2 | 2 | - | S129 p.129 |
| PASS | block 2: H3 end 1 | 5 | 5.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: K2 end 1 | 3.15 | 3.1500 | +-0.005 | S129 p.129 |
| PASS | block 2: H3 end 2 | 5 | 5.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: K2 end 2 | 3.15 | 3.1500 | +-0.005 | S129 p.129 |
| PASS | block 2: top port count | 2 | 2 | - | S129 p.129 |
| PASS | block 2: K1 end 1 | 15.45 | 15.4500 | +-0.005 | S129 p.129 |
| PASS | block 2: K1 end 2 | 15.45 | 15.4500 | +-0.005 | S129 p.129 |
| PASS | block 2: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 2: grease fitting center X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: grease fitting end contact | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: G | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H2 | 6 | 6.0000 | +-0.005 | S129 p.129 |
| GAP | block 2: block_kg | .35 | - | - | S129 p.129 |
| GAP | block 2: support r2_max | 0.4 | - | - | S127 p.127 |
| GAP | block 2: support E2 | 7 | - | - | S127 p.127 |
| GAP | block 2: oring_do | 2.5 | - | - | S124 p.124 |
| GAP | block 2: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 2: Tmax | 5.7 | - | - | S124 p.124 |
| GAP | block 2: t1 | 2 | - | - | S125 p.125 |
| GAP | block 2: t2 | 1 | - | - | S125 p.125 |
| GAP | block 2: maximum protection projection length | 77.2 | - | - | S126 p.126 |
| PASS | block 2: separate from previous block | yes | yes | - | Assembly integrity; block spacing is a display choice, not a catalog dimension |
| PASS | block 2: H above rail base | 27 | 27.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H1 above rail base | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: N left | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: N right | 10 | 10.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: within the rail length | yes | yes | - | S120 p.120 |

## Pictures (ours only)

![proof-qwh27ca2r460z0p-section.png](shots/proof-qwh27ca2r460z0p-section.png)
![proof-qwh27ca2r460z0p-part.png](shots/proof-qwh27ca2r460z0p-part.png)

`proof-qwh27ca2r460z0p-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
