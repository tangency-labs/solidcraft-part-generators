# Proof: QWH35CA2R760ZBSP

Generator `hiwin.qw.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qw-assembly/, the way a user gets it.

Source: HIWIN G99TE24-2410 (2024), printed p.129.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QWH35CA2R760ZBSP    # writes .proof/QWH35CA2R760ZBSP/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the H27 drawing for H35; the overlay is not to scale for this size (printed p.129). Declared gaps (shown, not counted as matching): rail: rail mass kg/m; rail: support r1_max; rail: support E1; block 1: block_kg; block 1: support r2_max; block 1: support E2; block 1: oring_do; block 1: oring_width; block 1: Tmax; block 1: t1; block 1: t2; block 1: maximum protection projection length; block 2: block_kg; block 2: support r2_max; block 2: support E2; block 2: oring_do; block 2: oring_width; block 2: Tmax; block 2: t1; block 2: t2; block 2: maximum protection projection length. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 5.468 mm. Catalog lines not modeled: max 21.404 mm (source to ours; 91053 samples). Source to ours: 95 % within 6.774 mm, mean 3.4302 mm. HIWIN prints the H27 drawing for H35; the overlay is not to scale for this size (printed p.129).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| W, mm | 100 | 100 | +0.00 % | ±0.005 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.129 |
| H, mm | 35 | 35 | +0.00 % | ±0.0143 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.129 |

Section of the inserted part: area 2042.295 mm², Iu 2162177.6 mm⁴, Iv 133532.6 mm⁴ (exact integrals over 36 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. End-view x/y scale ratio: 0.803683; isotropic scale retained.
2. Half-stroke uncertainty at this size: +/-0.208609 mm.
3. Runtime limitation: the proof build records edges of only the first body, and the section engine requires edges on the selected plane. The selected plane is the actual end face. These hooks do not establish a combined assembly section. The artwork vectors and raster are mapped from (X, Z) to the Y-plane axes (Z, X). Body selection must be resolved and end-face edges validated in CI before these diagnostic overlays can be used as proof.
4. Printed W and H set the two axis scales; they are not independent drawing checks.
5. The end view shows end caps, hidden lines and fittings; the plane at the first end face selects existing boundary edges rather than requesting an unsupported interior slice. Projected fittings and hidden lines are not section boundaries. Block and rail sections were read from these views, so agreement is not an independent confirmation.
6. H35 uses the 27 artwork and W21 and W27 the 35 artwork, scaled between printed dimensions.
7. No density or material composition is cited; printed masses remain GAPs, with no pass credit.

## The generator's spec check on the inserted part (315 of 315 pass, 21 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | assembly block count | 2 | 2 | - | S120 p.120 |
| PASS | rail: one closed rail | 1 | 1 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WR | 69 | 69.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail length | 760 | 760.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: HR | 19 | 19.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail center X | 0 | 0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail base Z | 0 | -0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: mounting position count (2 x n) | 20 | 20 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 1 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 1 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 1 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 1 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 2 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 2 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 from end | 100 | 100.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 2 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 from end | 100 | 100.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 2 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 3 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 3 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 from end | 180 | 180.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 3 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 from end | 180 | 180.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 3 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 4 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 4 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 4 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 4 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 5 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 5 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 from end | 340 | 340.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 5 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 from end | 340 | 340.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 5 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 6 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 6 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 from end | 420 | 420.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 6 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 from end | 420 | 420.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 6 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 7 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 7 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 from end | 500 | 500.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 7 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 from end | 500 | 500.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 7 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 8 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 8 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 from end | 580 | 580.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 8 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 from end | 580 | 580.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 8 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 9 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 9 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 from end | 660 | 660.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 9 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 from end | 660 | 660.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 9 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 10 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 10 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 from end | 740 | 740.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 10 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 center X | -20 | -20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 from end | 740 | 740.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 10 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 11 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 11 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 11 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 from end | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 11 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 12 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 12 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 from end | 100 | 100.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 12 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 from end | 100 | 100.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 12 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 13 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 13 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 from end | 180 | 180.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 13 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 from end | 180 | 180.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 13 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 14 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 14 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 14 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 from end | 260 | 260.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 14 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 15 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 15 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 from end | 340 | 340.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 15 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 from end | 340 | 340.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 15 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 16 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 16 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 from end | 420 | 420.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 16 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 from end | 420 | 420.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 16 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 17 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 17 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 17 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 17 from end | 500 | 500.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 17 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 17 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 17 from end | 500 | 500.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 17 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 18 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 18 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 18 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 18 from end | 580 | 580.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 18 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 18 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 18 from end | 580 | 580.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 18 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 19 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 19 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 19 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 19 from end | 660 | 660.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 19 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 19 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 19 from end | 660 | 660.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 19 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 20 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 20 | 7 | 7.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 20 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 20 from end | 740 | 740.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 20 | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 20 center X | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 20 from end | 740 | 740.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 20 | 9 | 9.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 1 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 2 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 3 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 4 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 5 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 6 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 7 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 8 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 9 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 10 | 40 | 40.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 1 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 2 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 3 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 4 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 5 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 6 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 7 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 8 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 9 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 start | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 finish | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 1 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 2 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 3 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 4 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 5 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 6 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 7 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 8 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 9 | 80 | 80.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 start | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 finish | 20 | 20.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: rail mass kg/m | 9.7 | - | - | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: support r1_max | 0.5 | - | - | S127 p.127 |
| GAP | rail: support E1 | 2.5 | - | - | S127 p.127 |
| PASS | block 1: one closed block | 1 | 1 | - | S129 p.129 |
| PASS | block 1: W | 100 | 100.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: L | 107 | 107.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H | 35 | 35.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H1 | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: L1 | 83 | 83.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: nominal mounting hole count | 6 | 6 | - | S129 p.129 |
| PASS | block 1: M nominal diameter 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 3 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 3 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 4 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 4 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 5 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 5 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: M nominal diameter 6 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: l thread depth 6 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: T side left | 13 | 13.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: T side right | 13 | 13.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B row 1 | 76 | 76.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 left row 1 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 right row 1 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 1.2 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 1.3 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B row 2 | 76 | 76.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 left row 2 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: B1 right row 2 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 2.2 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting row alignment 2.3 | 0 | -0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 1 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 1 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 2 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: C column 3 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: mounting pattern centered on block | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: middle mounting column X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: side screw axis count | 2 | 2 | - | S129 p.129 |
| PASS | block 1: H3 end 1 | 6.5 | 6.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: K2 end 1 | 5.5 | 5.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: H3 end 2 | 6.5 | 6.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: K2 end 2 | 5.5 | 5.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: top port count | 2 | 2 | - | S129 p.129 |
| PASS | block 1: K1 end 1 | 21.5 | 21.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: K1 end 2 | 21.5 | 21.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 1: grease fitting center X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: grease fitting end contact | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: G | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| GAP | block 1: block_kg | 1.1 | - | - | S129 p.129 |
| GAP | block 1: support r2_max | 0.5 | - | - | S127 p.127 |
| GAP | block 1: support E2 | 10 | - | - | S127 p.127 |
| GAP | block 1: oring_do | 4.5 | - | - | S124 p.124 |
| GAP | block 1: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 1: Tmax | 7.6 | - | - | S124 p.124 |
| GAP | block 1: t1 | 2 | - | - | S125 p.125 |
| GAP | block 1: t2 | 1.5 | - | - | S125 p.125 |
| GAP | block 1: maximum protection projection length | 111 | - | - | S126 p.126 |
| PASS | block 1: H above rail base | 35 | 35.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: H1 above rail base | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 1: N left | 15.5 | 15.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: N right | 15.5 | 15.5000 | +-0.005 | S129 p.129 |
| PASS | block 1: within the rail length | yes | yes | - | S120 p.120 |
| PASS | block 2: one closed block | 1 | 1 | - | S129 p.129 |
| PASS | block 2: W | 100 | 100.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: L | 107 | 107.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H | 35 | 35.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H1 | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: L1 | 83 | 83.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: nominal mounting hole count | 6 | 6 | - | S129 p.129 |
| PASS | block 2: M nominal diameter 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 1 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 3 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 3 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 4 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 4 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 5 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 5 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: M nominal diameter 6 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: l thread depth 6 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: T side left | 13 | 13.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: T side right | 13 | 13.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B row 1 | 76 | 76.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 left row 1 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 right row 1 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 1.2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 1.3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B row 2 | 76 | 76.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 left row 2 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: B1 right row 2 | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 2.2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting row alignment 2.3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 1 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 1 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 2 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: C column 3 | 50 | 50.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: mounting pattern centered on block | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: middle mounting column X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: side screw axis count | 2 | 2 | - | S129 p.129 |
| PASS | block 2: H3 end 1 | 6.5 | 6.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: K2 end 1 | 5.5 | 5.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: H3 end 2 | 6.5 | 6.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: K2 end 2 | 5.5 | 5.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: top port count | 2 | 2 | - | S129 p.129 |
| PASS | block 2: K1 end 1 | 21.5 | 21.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: K1 end 2 | 21.5 | 21.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 2: grease fitting center X | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: grease fitting end contact | 0 | 0.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: G | 12 | 12.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H2 | 8 | 8.0000 | +-0.005 | S129 p.129 |
| GAP | block 2: block_kg | 1.1 | - | - | S129 p.129 |
| GAP | block 2: support r2_max | 0.5 | - | - | S127 p.127 |
| GAP | block 2: support E2 | 10 | - | - | S127 p.127 |
| GAP | block 2: oring_do | 4.5 | - | - | S124 p.124 |
| GAP | block 2: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 2: Tmax | 7.6 | - | - | S124 p.124 |
| GAP | block 2: t1 | 2 | - | - | S125 p.125 |
| GAP | block 2: t2 | 1.5 | - | - | S125 p.125 |
| GAP | block 2: maximum protection projection length | 111 | - | - | S126 p.126 |
| PASS | block 2: separate from previous block | yes | yes | - | Assembly integrity; block spacing is a display choice, not a catalog dimension |
| PASS | block 2: H above rail base | 35 | 35.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: H1 above rail base | 4 | 4.0000 | +-0.005 | S129 p.129 |
| PASS | block 2: N left | 15.5 | 15.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: N right | 15.5 | 15.5000 | +-0.005 | S129 p.129 |
| PASS | block 2: within the rail length | yes | yes | - | S120 p.120 |

## Pictures (ours only)

![proof-qwh35ca2r760zbsp-section.png](shots/proof-qwh35ca2r760zbsp-section.png)
![proof-qwh35ca2r760zbsp-part.png](shots/proof-qwh35ca2r760zbsp-part.png)

`proof-qwh35ca2r760zbsp-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
