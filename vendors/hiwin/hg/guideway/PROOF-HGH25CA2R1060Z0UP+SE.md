# Proof: HGH25CA2R1060Z0UP+SE

Generator `hiwin.hg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hg-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410 printed p.43, table (6).

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HGH25CA2R1060Z0UP+SE    # writes .proof/HGH25CA2R1060Z0UP+SE/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): Block mass kg; Rail mass kg/m; block mass kg; rail mass kg/m; catalog outline. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.031 mm. Catalog lines not modeled: max 0.501 mm (source to ours; 5829 samples). Source to ours: 95 % within 0.030 mm, mean 0.0173 mm. The drawing's line is 0.23 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 23 | - | 23 | +0.000 | 0.005 | match | Printed rail envelope; drawn-only profile |
| HR | 1 | 22 | - | 22 | +0.000 | 0.005 | match | Printed rail envelope; drawn-only profile |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|
| Block mass kg | 0.51 | - | - | ±0 % | **GAP** | S7 p.38 table (1); no density fitting DECLARED GAP: Balls, seals, end caps and complete bearing internals omitted; no cited density. |
| Rail mass kg/m | 3.21 | - | - | ±0 % | **GAP** | S7 p.38 table (1); no density fitting DECLARED GAP: Drawn-only rail profile; no cited density. |

Section of the inserted part: area 434.899 mm², Iu 18446.2 mm⁴, Iv 15236.5 mm⁴ (exact integrals over 40 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic rail end-face comparison at x=0, before the first mounting hole. The rail includes measured raceways, waist, corners and base relief.
2. Printed p.43 depicts size 25; other sizes scale its outline by WR and HR. Two-axis scale ratio x/y: 0.999996; source scales x/y: 2.130474/2.130482 pt/mm; half-stroke uncertainty x/y: 0.117345/0.117344 mm. The overlay retains one isotropic scale; schematic distortion is not corrected. No back-solving or tuning.
3. Top-mounted rails use the same external profile schematic; hidden bottom-mount thread lines are excluded by stroke width. No hole comparison is claimed by this section.
4. Rail outline is drawn-only, appearance approximate; reading accuracy is 0.1174 mm at size 25.
5. GAP: block balls, seals and end caps are omitted; envelope volumes cannot establish catalog masses.

## The generator's spec check on the inserted part (403 of 403 pass, 3 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | rail datum start X | 0 | 0.0000 | +-0.005 | S7 p.37-43 |
| PASS | rail datum left Y | -11.5 | -11.5000 | +-0.005 | S7 p.37-43 |
| PASS | rail datum base Z | 0 | -0.0000 | +-0.005 | S7 p.37-43 |
| PASS | rail length | 1060 | 1060.0000 | +-0.005 | S7 p.37-43 |
| PASS | rail WR | 23 | 23.0000 | +-0.005 | S7 p.37-43 |
| PASS | rail HR | 22 | 22.0000 | +-0.005 | S7 p.37-43 |
| PASS | rail d hole count | 18 | 18 | - | S7 p.38-43 |
| PASS | rail d diameter 1 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 1 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 2 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 2 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 3 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 3 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 4 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 4 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 5 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 5 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 6 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 6 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 7 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 7 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 8 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 8 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 9 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 9 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 10 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 10 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 11 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 11 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 12 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 12 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 13 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 13 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 14 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 14 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 15 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 15 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 16 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 16 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 17 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 17 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d diameter 18 | 7 | 7.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d centerline 18 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d E left | 20 | 20.0000 | +-0.005 | S7 p.37 |
| PASS | rail d E right | 20 | 20.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 1 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 2 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 3 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 4 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 5 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 6 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 7 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 8 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 9 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 10 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 11 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 12 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 13 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 14 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 15 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 16 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d P 17 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D hole count | 18 | 18 | - | S7 p.38-43 |
| PASS | rail D diameter 1 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 1 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 2 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 2 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 3 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 3 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 4 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 4 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 5 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 5 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 6 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 6 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 7 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 7 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 8 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 8 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 9 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 9 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 10 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 10 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 11 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 11 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 12 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 12 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 13 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 13 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 14 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 14 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 15 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 15 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 16 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 16 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 17 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 17 | 0 | 0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D diameter 18 | 11 | 11.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D centerline 18 | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail D E left | 20 | 20.0000 | +-0.005 | S7 p.37 |
| PASS | rail D E right | 20 | 20.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 1 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 2 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 3 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 4 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 5 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 6 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 7 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 8 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 9 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 10 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 11 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 12 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 13 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 14 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 15 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 16 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail D P 17 | 60 | 60.0000 | +-0.005 | S7 p.37 |
| PASS | rail d bore depth axis count | 18 | 18 | - | S7 p.38-43 |
| PASS | rail d bore depth 1 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 1 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 1 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 2 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 2 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 2 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 3 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 3 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 3 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 4 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 4 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 4 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 5 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 5 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 5 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 6 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 6 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 6 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 7 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 7 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 7 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 8 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 8 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 8 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 9 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 9 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 9 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 10 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 10 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 10 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 11 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 11 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 11 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 12 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 12 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 12 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 13 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 13 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 13 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 14 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 14 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 14 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 15 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 15 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 15 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 16 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 16 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 16 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 17 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 17 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 17 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 18 | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 18 bottom Z | 0 | -0.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail d bore depth 18 top Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h axis count | 18 | 18 | - | S7 p.38-43 |
| PASS | rail h 1 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 1 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 1 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 2 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 2 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 2 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 3 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 3 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 3 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 4 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 4 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 4 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 5 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 5 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 5 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 6 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 6 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 6 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 7 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 7 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 7 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 8 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 8 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 8 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 9 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 9 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 9 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 10 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 10 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 10 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 11 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 11 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 11 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 12 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 12 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 12 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 13 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 13 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 13 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 14 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 14 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 14 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 15 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 15 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 15 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 16 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 16 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 16 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 17 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 17 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 17 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 18 | 9 | 9.0000 | +-0.005 | S7 p.38-43 |
| PASS | rail h 18 bottom Z | 13 | 12.9999 | +-0.005 | S7 p.38-43 |
| PASS | rail h 18 top Z | 22 | 21.9999 | +-0.005 | S7 p.38-43 |
| PASS | steel block instance count | 2 | 2 | - | S7 p.22-23; ordered block count |
| PASS | block 1 L1 | 58 | 58.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 1 W | 48 | 48.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 1 H | 40 | 40.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 1 H1 | 5.5 | 5.5000 | +-0.005 | S7 p.38-42 |
| PASS | block 1 L | 84 | 84.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 1 channel boundary count | 34 | 34 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 0 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 1 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 2 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 3 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 4 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 5 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 6 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 7 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 8 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 9 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 10 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 11 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 12 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 13 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 14 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 15 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 16 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 17 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 18 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 19 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 20 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 21 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 22 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 23 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 24 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 25 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 26 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 27 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 28 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 29 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 30 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 31 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 32 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 channel vertex 33 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 1 T side -1 | 8 | 8.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 T side 1 | 8 | 8.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 end envelope count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K1 axis count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K1 -1 | 15.7 | 15.7000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 K2 axis count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K2 -1 | 6 | 6.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 H3 -1 | 9 | 9.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 end envelope count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K1 axis count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K1 1 | 15.7 | 15.7000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 K2 axis count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 K2 1 | 6 | 6.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 H3 1 | 9 | 9.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 grease envelope count | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 1 G | 12 | 12.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 H2 | 10 | 10.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 1 mounting hole count | 4 | 4 | - | S7 p.38-43 |
| PASS | block 1 mounting diameter 1 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting diameter 2 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting diameter 3 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting diameter 4 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 C | 35 | 35.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 B | 35 | 35.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting grid 465.49999999999994,-17.500000000000092 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 1 mounting grid 465.49999999999994,17.49999999999991 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 1 mounting grid 500.5,-17.500000000000092 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 1 mounting grid 500.5,17.49999999999991 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 1 B1 left | 6.5 | 6.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 C end margin left | 11.5 | 11.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 B1 right | 6.5 | 6.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 C end margin right | 11.5 | 11.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 assembly N left | 12.5 | 12.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 assembly N right | 12.5 | 12.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l axis count | 4 | 4 | - | S7 p.38-43 |
| PASS | block 1 mounting depth l 1 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 1 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 1 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 2 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 2 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 2 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 3 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 3 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 3 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 4 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 4 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 1 mounting depth l 4 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 L1 | 58 | 58.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 2 W | 48 | 48.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 2 H | 40 | 40.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 2 H1 | 5.5 | 5.5000 | +-0.005 | S7 p.38-42 |
| PASS | block 2 L | 84 | 84.0000 | +-0.005 | S7 p.38-42 |
| PASS | block 2 channel boundary count | 34 | 34 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 0 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 1 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 2 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 3 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 4 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 5 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 6 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 7 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 8 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 9 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 10 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 11 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 12 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 13 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 14 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 15 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 16 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 17 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 18 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 19 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 20 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 21 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 22 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 23 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 24 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 25 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 26 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 27 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 28 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 29 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 30 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 31 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 32 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 channel vertex 33 | 1 | 1 | - | S7 p.43; drawn, not printed; 0.3 mm clearance |
| PASS | block 2 T side -1 | 8 | 8.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 T side 1 | 8 | 8.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 end envelope count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K1 axis count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K1 -1 | 15.7 | 15.7000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 K2 axis count -1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K2 -1 | 6 | 6.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 H3 -1 | 9 | 9.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 end envelope count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K1 axis count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K1 1 | 15.7 | 15.7000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 K2 axis count 1 | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 K2 1 | 6 | 6.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 H3 1 | 9 | 9.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 grease envelope count | 1 | 1 | - | S7 p.38 table (1) |
| PASS | block 2 G | 12 | 12.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 H2 | 10 | 10.0000 | +-0.005 | S7 p.38 table (1) |
| PASS | block 2 mounting hole count | 4 | 4 | - | S7 p.38-43 |
| PASS | block 2 mounting diameter 1 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting diameter 2 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting diameter 3 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting diameter 4 | 6 | 6.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 C | 35 | 35.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 B | 35 | 35.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting grid 559.5,-17.500000000000092 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 2 mounting grid 559.5,17.49999999999991 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 2 mounting grid 594.5,-17.500000000000092 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 2 mounting grid 594.5,17.49999999999991 | 1 | 1 | - | S7 p.38-43 |
| PASS | block 2 B1 left | 6.5 | 6.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 C end margin left | 11.5 | 11.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 B1 right | 6.5 | 6.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 C end margin right | 11.5 | 11.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 assembly N left | 12.5 | 12.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 assembly N right | 12.5 | 12.5000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l axis count | 4 | 4 | - | S7 p.38-43 |
| PASS | block 2 mounting depth l 1 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 1 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 1 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 2 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 2 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 2 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 3 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 3 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 3 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 4 | 8 | 8.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 4 bottom Z | 32 | 32.0000 | +-0.005 | S7 p.38-43 |
| PASS | block 2 mounting depth l 4 top Z | 40 | 40.0000 | +-0.005 | S7 p.38-43 |
| GAP | block mass kg | 0.51 | - | - | S7 p.38 table (1) |
| GAP | rail mass kg/m | 3.21 | - | - | S7 p.38 table (1) |
| GAP | catalog outline | 0 | - | - | S7 p.38-43 |

## Pictures (ours only)

![proof-hgh25ca2r1060z0up-se-section.png](shots/proof-hgh25ca2r1060z0up-se-section.png)
![proof-hgh25ca2r1060z0up-se-part.png](shots/proof-hgh25ca2r1060z0up-se-part.png)

`proof-hgh25ca2r1060z0up-se-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
