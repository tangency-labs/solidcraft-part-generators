# Proof: QWW21CC2R380ZAUP

Generator `hiwin.qw.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qw-assembly/, the way a user gets it.

Source: HIWIN G99TE24-2410 (2024), printed p.130.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QWW21CC2R380ZAUP    # writes .proof/QWW21CC2R380ZAUP/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the W35 drawing for W21; the overlay is not to scale for this size (printed p.130). Declared gaps (shown, not counted as matching): rail: rail mass kg/m; rail: support r1_max; rail: support E1; block 1: block_kg; block 1: support r2_max; block 1: support E2; block 1: oring_do; block 1: oring_width; block 1: Tmax; block 1: t1; block 1: t2; block 1: maximum protection projection length; block 2: block_kg; block 2: support r2_max; block 2: support E2; block 2: oring_do; block 2: oring_width; block 2: Tmax; block 2: t1; block 2: t2; block 2: maximum protection projection length. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 1.540 mm. Catalog lines not modeled: max 11.200 mm (source to ours; 87636 samples). Source to ours: 95 % within 4.611 mm, mean 2.3256 mm. HIWIN prints the W35 drawing for W21; the overlay is not to scale for this size (printed p.130).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| W, mm | 68 | 68 | +0.00 % | ±0.00735 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.130 |
| H, mm | 21 | 21 | +0.00 % | ±0.0238 % | match | Named Rail and Block body bounds from inspect.measure; HIWIN G99TE24-2410 (2024), printed p.130 |

Section of the inserted part: area 829.267 mm², Iu 350089.9 mm⁴, Iv 17710.4 mm⁴ (exact integrals over 40 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. End-view x/y scale ratio: 1.058808; isotropic scale retained.
2. Half-stroke uncertainty at this size: +/-0.127862 mm.
3. Runtime limitation: the proof build records edges of only the first body, and the section engine requires edges on the selected plane. The selected plane is the actual end face. These hooks do not establish a combined assembly section. The artwork vectors and raster are mapped from (X, Z) to the Y-plane axes (Z, X). Body selection must be resolved and end-face edges validated in CI before these diagnostic overlays can be used as proof.
4. Printed W and H set the two axis scales; they are not independent drawing checks.
5. The end view shows end caps, hidden lines and fittings; the plane at the first end face selects existing boundary edges rather than requesting an unsupported interior slice. Projected fittings and hidden lines are not section boundaries. Block and rail sections were read from these views, so agreement is not an independent confirmation.
6. H35 uses the 27 artwork and W21 and W27 the 35 artwork, scaled between printed dimensions.
7. No density or material composition is cited; printed masses remain GAPs, with no pass credit.

## The generator's spec check on the inserted part (269 of 269 pass, 21 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | assembly block count | 2 | 2 | - | S120 p.120 |
| PASS | rail: one closed rail | 1 | 1 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WR | 37 | 37.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail length | 380 | 380.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: HR | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail center X | 0 | 0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: rail base Z | 0 | -0.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: mounting position count (2 x n) | 16 | 16 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 1 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 1 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 1 from end | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 1 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 1 from end | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 1 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 2 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 2 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 2 from end | 65 | 65.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 2 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 2 from end | 65 | 65.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 2 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 3 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 3 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 3 from end | 115 | 115.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 3 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 3 from end | 115 | 115.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 3 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 4 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 4 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 4 from end | 165 | 165.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 4 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 4 from end | 165 | 165.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 4 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 5 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 5 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 5 from end | 215 | 215.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 5 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 5 from end | 215 | 215.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 5 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 6 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 6 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 6 from end | 265 | 265.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 6 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 6 from end | 265 | 265.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 6 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 7 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 7 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 7 from end | 315 | 315.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 7 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 7 from end | 315 | 315.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 7 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 8 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 8 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 8 from end | 365 | 365.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 8 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 center X | -11 | -11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 8 from end | 365 | 365.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 8 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 9 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 9 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 9 from end | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 9 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 9 from end | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 9 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 10 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 10 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 10 from end | 65 | 65.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 10 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 10 from end | 65 | 65.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 10 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 11 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 11 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 11 from end | 115 | 115.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 11 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 11 from end | 115 | 115.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 11 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 12 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 12 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 12 from end | 165 | 165.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 12 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 12 from end | 165 | 165.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 12 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 13 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 13 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 13 from end | 215 | 215.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 13 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 13 from end | 215 | 215.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 13 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 14 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 14 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 14 from end | 265 | 265.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 14 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 14 from end | 265 | 265.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 14 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 15 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 15 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 15 from end | 315 | 315.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 15 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 15 from end | 315 | 315.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 15 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: coaxial bore surfaces 16 | 2 | 2 | - | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d diameter 16 | 4.5 | 4.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: d hole 16 from end | 365 | 365.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D diameter 16 | 7.5 | 7.5000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 center X | 11 | 11.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: D hole 16 from end | 365 | 365.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: h counterbore 16 | 5.3 | 5.3000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 1 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 2 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 3 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 4 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 5 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 6 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 7 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: WB 8 | 22 | 22.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 1 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 2 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 3 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 4 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 5 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 6 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 1 interval 7 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 start | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 1 finish | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 1 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 2 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 3 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 4 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 5 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 6 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: P row 2 interval 7 | 50 | 50.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 start | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| PASS | rail: E row 2 finish | 15 | 15.0000 | +-0.005 | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: rail mass kg/m | 3 | - | - | S129 p.129; S128 p.128 Table 2-7-18 |
| GAP | rail: support r1_max | 0.4 | - | - | S127 p.127 |
| GAP | rail: support E1 | 2.5 | - | - | S127 p.127 |
| PASS | block 1: one closed block | 1 | 1 | - | S130 p.130 |
| PASS | block 1: W | 68 | 68.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: L | 59 | 59.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: H | 21 | 21.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: H1 | 3 | 3.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: L1 | 41.7 | 41.7000 | +-0.005 | S130 p.130 |
| PASS | block 1: nominal mounting hole count | 6 | 6 | - | S130 p.130 |
| PASS | block 1: M nominal diameter 1 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: M nominal diameter 2 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: M nominal diameter 3 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: M nominal diameter 4 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: M nominal diameter 5 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: M nominal diameter 6 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: T side left | 7.3 | 7.3000 | +-0.005 | S130 p.130 |
| PASS | block 1: T1 underside left | 8 | 8.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: T side right | 7.3 | 7.3000 | +-0.005 | S130 p.130 |
| PASS | block 1: T1 underside right | 8 | 8.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B row 1 | 60 | 60.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B1 left row 1 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B1 right row 1 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting row alignment 1.2 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting row alignment 1.3 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B row 2 | 60 | 60.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B1 left row 2 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: B1 right row 2 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting row alignment 2.2 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting row alignment 2.3 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: C column 1 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting column alignment 1 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: C column 2 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: C column 3 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: mounting pattern centered on block | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: middle mounting column X | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: side screw axis count | 2 | 2 | - | S130 p.130 |
| PASS | block 1: H3 end 1 | 4.2 | 4.2000 | +-0.005 | S130 p.130 |
| PASS | block 1: K2 end 1 | 3.65 | 3.6500 | +-0.005 | S130 p.130 |
| PASS | block 1: H3 end 2 | 4.2 | 4.2000 | +-0.005 | S130 p.130 |
| PASS | block 1: K2 end 2 | 3.65 | 3.6500 | +-0.005 | S130 p.130 |
| PASS | block 1: top port count | 2 | 2 | - | S130 p.130 |
| PASS | block 1: K1 end 1 | 9.68 | 9.6800 | +-0.005 | S130 p.130 |
| PASS | block 1: K1 end 2 | 9.68 | 9.6800 | +-0.005 | S130 p.130 |
| PASS | block 1: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 1: grease fitting center X | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: grease fitting end contact | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: G | 12 | 12.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: H2 | 4.5 | 4.5000 | +-0.005 | S130 p.130 |
| GAP | block 1: block_kg | .23 | - | - | S130 p.130 |
| GAP | block 1: support r2_max | 0.4 | - | - | S127 p.127 |
| GAP | block 1: support E2 | 5 | - | - | S127 p.127 |
| GAP | block 1: oring_do | 2.5 | - | - | S124 p.124 |
| GAP | block 1: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 1: Tmax | 4.2 | - | - | S124 p.124 |
| GAP | block 1: t1 | 2 | - | - | S125 p.125 |
| GAP | block 1: t2 | 1 | - | - | S125 p.125 |
| GAP | block 1: maximum protection projection length | 63 | - | - | S126 p.126 |
| PASS | block 1: H above rail base | 21 | 21.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: H1 above rail base | 3 | 3.0000 | +-0.005 | S130 p.130 |
| PASS | block 1: N left | 15.5 | 15.5000 | +-0.005 | S130 p.130 |
| PASS | block 1: N right | 15.5 | 15.5000 | +-0.005 | S130 p.130 |
| PASS | block 1: within the rail length | yes | yes | - | S120 p.120 |
| PASS | block 2: one closed block | 1 | 1 | - | S130 p.130 |
| PASS | block 2: W | 68 | 68.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: L | 59 | 59.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: H | 21 | 21.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: H1 | 3 | 3.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: L1 | 41.7 | 41.7000 | +-0.005 | S130 p.130 |
| PASS | block 2: nominal mounting hole count | 6 | 6 | - | S130 p.130 |
| PASS | block 2: M nominal diameter 1 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: M nominal diameter 2 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: M nominal diameter 3 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: M nominal diameter 4 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: M nominal diameter 5 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: M nominal diameter 6 | 5 | 5.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: T side left | 7.3 | 7.3000 | +-0.005 | S130 p.130 |
| PASS | block 2: T1 underside left | 8 | 8.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: T side right | 7.3 | 7.3000 | +-0.005 | S130 p.130 |
| PASS | block 2: T1 underside right | 8 | 8.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B row 1 | 60 | 60.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B1 left row 1 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B1 right row 1 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting row alignment 1.2 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting row alignment 1.3 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B row 2 | 60 | 60.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B1 left row 2 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: B1 right row 2 | 4 | 4.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting row alignment 2.2 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting row alignment 2.3 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: C column 1 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting column alignment 1 | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: C column 2 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting column alignment 2 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: C column 3 | 29 | 29.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting column alignment 3 | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: mounting pattern centered on block | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: middle mounting column X | 0 | -0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: side screw axis count | 2 | 2 | - | S130 p.130 |
| PASS | block 2: H3 end 1 | 4.2 | 4.2000 | +-0.005 | S130 p.130 |
| PASS | block 2: K2 end 1 | 3.65 | 3.6500 | +-0.005 | S130 p.130 |
| PASS | block 2: H3 end 2 | 4.2 | 4.2000 | +-0.005 | S130 p.130 |
| PASS | block 2: K2 end 2 | 3.65 | 3.6500 | +-0.005 | S130 p.130 |
| PASS | block 2: top port count | 2 | 2 | - | S130 p.130 |
| PASS | block 2: K1 end 1 | 9.68 | 9.6800 | +-0.005 | S130 p.130 |
| PASS | block 2: K1 end 2 | 9.68 | 9.6800 | +-0.005 | S130 p.130 |
| PASS | block 2: closed grease fitting | yes | yes | - | Model integrity; grease fitting appearance is approximate |
| PASS | block 2: grease fitting center X | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: grease fitting end contact | 0 | 0.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: G | 12 | 12.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: H2 | 4.5 | 4.5000 | +-0.005 | S130 p.130 |
| GAP | block 2: block_kg | .23 | - | - | S130 p.130 |
| GAP | block 2: support r2_max | 0.4 | - | - | S127 p.127 |
| GAP | block 2: support E2 | 5 | - | - | S127 p.127 |
| GAP | block 2: oring_do | 2.5 | - | - | S124 p.124 |
| GAP | block 2: oring_width | 1.5 | - | - | S124 p.124 |
| GAP | block 2: Tmax | 4.2 | - | - | S124 p.124 |
| GAP | block 2: t1 | 2 | - | - | S125 p.125 |
| GAP | block 2: t2 | 1 | - | - | S125 p.125 |
| GAP | block 2: maximum protection projection length | 63 | - | - | S126 p.126 |
| PASS | block 2: separate from previous block | yes | yes | - | Assembly integrity; block spacing is a display choice, not a catalog dimension |
| PASS | block 2: H above rail base | 21 | 21.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: H1 above rail base | 3 | 3.0000 | +-0.005 | S130 p.130 |
| PASS | block 2: N left | 15.5 | 15.5000 | +-0.005 | S130 p.130 |
| PASS | block 2: N right | 15.5 | 15.5000 | +-0.005 | S130 p.130 |
| PASS | block 2: within the rail length | yes | yes | - | S120 p.120 |

## Pictures (ours only)

![proof-qww21cc2r380zaup-section.png](shots/proof-qww21cc2r380zaup-section.png)
![proof-qww21cc2r380zaup-part.png](shots/proof-qww21cc2r380zaup-part.png)

`proof-qww21cc2r380zaup-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
