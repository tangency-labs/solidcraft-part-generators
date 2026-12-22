# CRG vector frame audit

HIWIN G99TE24-2410 (2024), dimension tables 2-10-11 (1)–(3), printed pp.183–185. Outline stroke: 0.5 pt,
verified with `tools/proof strokes` on each supplied single-page vector PDF.
Values below are drawing readings, not additional printed dimensions. No value
is back-solved. X and Y scales use the printed W/H or WR/HR independently.
Half-stroke uncertainties are 0.25 pt divided by the corresponding scale.

The main proof panel reads the first body: the block end face for block
codes, or the rail end face for rail and assembly codes. Assembly proofs
also write local `assembly-end.svg` and `assembly-end.json` through the
independent proof hook. These project the measured rail end at x = 0 and
first block end at the start of L1 into their common Y/Z frame. They are an
end projection of two existing faces, not a cut through a common X plane.
The block position follows the reader's declared appearance spacing.

The supplemental overlay includes both catalog outline chains, calibrated
by printed W/H independently on each axis. Its JSON records the two face
planes, X/Y ratio, half-stroke uncertainty per axis, and bidirectional outline
distance. Distance is reported without a pass claim: the schematic contains
front-face details absent from the measured steel faces. Caps, seals, grease
fitting, cover strip and other blocks are excluded. These drawing-bearing
artifacts stay local and are never copied into public proof pages. Generation
and visual review still require CI or an authorized SolidCraft proof run.

| Model | Printed page | X pt/mm | Y pt/mm | X/Y | X uncertainty mm | Y uncertainty mm |
| --- | --- | --- | --- | --- | --- | --- |
| CRGH15CA | 183 | 2.131397 | 2.033532 | 1.048126 | 0.117294 | 0.122939 |
| CRGH20CA | 183 | 1.646989 | 1.674674 | 0.983468 | 0.151792 | 0.149283 |
| CRGH20HA | 183 | 1.646989 | 1.674674 | 0.983468 | 0.151792 | 0.149283 |
| CRGH25CA | 183 | 1.509740 | 1.423472 | 1.060603 | 0.165591 | 0.175627 |
| CRGH25HA | 183 | 1.509740 | 1.423472 | 1.060603 | 0.165591 | 0.175627 |
| CRGH30CA | 183 | 1.207792 | 1.265309 | 0.954543 | 0.206989 | 0.197580 |
| CRGH30HA | 183 | 1.207792 | 1.265309 | 0.954543 | 0.206989 | 0.197580 |
| CRGH35CA | 183 | 1.035250 | 1.035253 | 0.999997 | 0.241488 | 0.241487 |
| CRGH35HA | 183 | 1.035250 | 1.035253 | 0.999997 | 0.241488 | 0.241487 |
| CRGH45CA | 183 | 0.842645 | 0.813413 | 1.035938 | 0.296685 | 0.307347 |
| CRGH45HA | 183 | 0.842645 | 0.813413 | 1.035938 | 0.296685 | 0.307347 |
| CRGH55CA | 183 | 0.724675 | 0.711736 | 1.018179 | 0.344982 | 0.351254 |
| CRGH55HA | 183 | 0.724675 | 0.711736 | 1.018179 | 0.344982 | 0.351254 |
| CRGH65CA | 183 | 0.575139 | 0.632654 | 0.909089 | 0.434678 | 0.395160 |
| CRGH65HA | 183 | 0.575139 | 0.632654 | 0.909089 | 0.434678 | 0.395160 |
| CRGL15CA | 184 | 2.076074 | 2.016733 | 1.029424 | 0.120420 | 0.123963 |
| CRGW15CC | 185 | 2.132862 | 2.004888 | 1.063831 | 0.117213 | 0.124695 |
| CRGL20CA | 184 | 1.604239 | 1.613387 | 0.994330 | 0.155837 | 0.154954 |
| CRGW20CC | 185 | 1.591183 | 1.603910 | 0.992065 | 0.157116 | 0.155869 |
| CRGL20HA | 184 | 1.604239 | 1.613387 | 0.994330 | 0.155837 | 0.154954 |
| CRGW20HC | 185 | 1.591183 | 1.603910 | 0.992065 | 0.157116 | 0.155869 |
| CRGL25CA | 184 | 1.470552 | 1.344489 | 1.093763 | 0.170004 | 0.185944 |
| CRGW25CC | 185 | 1.432064 | 1.336592 | 1.071430 | 0.174573 | 0.187043 |
| CRGL25HA | 184 | 1.470552 | 1.344489 | 1.093763 | 0.170004 | 0.185944 |
| CRGW25HC | 185 | 1.432064 | 1.336592 | 1.071430 | 0.174573 | 0.187043 |
| CRGL30CA | 184 | 1.176442 | 1.152419 | 1.020845 | 0.212505 | 0.216935 |
| CRGW30CC | 185 | 1.113828 | 1.145650 | 0.972223 | 0.224451 | 0.218217 |
| CRGL30HA | 184 | 1.176442 | 1.152419 | 1.020845 | 0.212505 | 0.216935 |
| CRGW30HC | 185 | 1.113828 | 1.145650 | 0.972223 | 0.224451 | 0.218217 |
| CRGL35CA | 184 | 1.008379 | 1.008367 | 1.000012 | 0.247923 | 0.247926 |
| CRGW35CC | 185 | 1.002445 | 1.002444 | 1.000001 | 0.249390 | 0.249391 |
| CRGL35HA | 184 | 1.008379 | 1.008367 | 1.000012 | 0.247923 | 0.247926 |
| CRGW35HC | 185 | 1.002445 | 1.002444 | 1.000001 | 0.249390 | 0.249391 |
| CRGL45CA | 184 | 0.820773 | 0.806693 | 1.017454 | 0.304591 | 0.309907 |
| CRGW45CC | 185 | 0.835371 | 0.801955 | 1.041668 | 0.299268 | 0.311738 |
| CRGL45HA | 184 | 0.820773 | 0.806693 | 1.017454 | 0.304591 | 0.309907 |
| CRGW45HC | 185 | 0.835371 | 0.801955 | 1.041668 | 0.299268 | 0.311738 |
| CRGL55CA | 184 | 0.705865 | 0.691451 | 1.020845 | 0.354175 | 0.361558 |
| CRGW55CC | 185 | 0.716032 | 0.687390 | 1.041668 | 0.349146 | 0.363695 |
| CRGL55HA | 184 | 0.705865 | 0.691451 | 1.020845 | 0.354175 | 0.361558 |
| CRGW55HC | 185 | 0.716032 | 0.687390 | 1.041668 | 0.349146 | 0.363695 |
| CRGW65CC | 185 | 0.589674 | 0.534637 | 1.102943 | 0.423963 | 0.467607 |
| CRGW65HC | 185 | 0.589674 | 0.534637 | 1.102943 | 0.423963 | 0.467607 |
| CRGR15 | 183 | 2.346567 | 1.907400 | 1.230244 | 0.106539 | 0.131068 |
| CRGR20 | 183 | 1.759925 | 1.498671 | 1.174323 | 0.142052 | 0.166814 |
| CRGR25 | 183 | 1.530370 | 1.333564 | 1.147579 | 0.163359 | 0.187468 |
| CRGR30 | 183 | 1.257089 | 1.124004 | 1.118403 | 0.198872 | 0.222419 |
| CRGR35 | 183 | 1.035250 | 1.042123 | 0.993405 | 0.241488 | 0.239895 |
| CRGR45 | 183 | 0.782189 | 0.828213 | 0.944429 | 0.319616 | 0.301855 |
| CRGR55 | 183 | 0.664123 | 0.715275 | 0.928486 | 0.376436 | 0.349516 |
| CRGR65 | 183 | 0.558706 | 0.593813 | 0.940879 | 0.447462 | 0.421008 |

## Channel clearance and corner correction

`data/channel.csv` replaces the earlier channel fractions in `profile.csv`.
Coordinates are in millimeters. Starting from the p.183 rail readings, the
principal right flank vertices (Y/WR, Z/HR) are (0.5, 0.288),
(0.3235, 0.472), (0.3235, 0.714), (0.5, 0.915), (0.5, 0.970),
(0.473, 1). The principal flanks enclose the small raceway lips. Offset
adjacent lines outward by 0.3 mm along their unit normals and intersect them;
the shared roof is Z = HR + 0.3 mm. CRGW adds the drawn rise described below. Mirror across Y = 0.
The lower wall extends through H1. This clearance is an allowance, not a
printed dimension. W, H, H1, T, mounting locations, WR and HR stay fixed.

`data/corners.csv` records the upper outer chamfer axis ratios from each
family's vector end view. They use separate printed W/H scales, like the
proof overlay; the schematic is not a configured drawing for each size.
The flange underside uses separate drawn horizontal and vertical chamfer ratios:
5.8569/47 and 6.2308/24. The schematic bottom is 3.2499 mm when calibrated
to CRGW15 W/H, versus printed H1 = 4 mm; printed H1 wins. The chamfer
therefore starts at H1 and does not lower the printed bottom to the schematic.
New real-model overlays and replies are required before claiming an improved
outline distance or replacing the prior measurement fixtures.

## Side walls and bottom chamfers

Only one size is drawn per page. The vectors below are the size-35 readings and the
same lines scaled by the printed W and H of a small and a large size, in mm from the
center plane and from the rail base (outline stroke 0.5 pt, half-stroke 0.24 to 0.25 mm
at size 35).

| Block | W/2 | Left wall, upper part | Left wall below the step | Right wall |
| --- | --- | --- | --- | --- |
| CRGH15 | 17 | -17.00, Z 21.89 to 27.24 | -16.76, Z 3.82 to 21.64 | 17.00, Z 4.07 to 27.24 |
| CRGH35 | 35 | -35.00, Z 43.00 to 53.50 | -34.50, Z 7.50 to 42.50 | 35.00, Z 8.00 to 53.50 |
| CRGH65 | 63 | -63.00, Z 70.36 to 87.55 | -62.10, Z 12.27 to 69.55 | 63.00, Z 13.09 to 87.55 |
| CRGL15 | 17 | -17.00, Z 21.50 to 23.25 | -16.76, Z 3.75 to 21.25 | 17.00, Z 4.00 to 23.25 |
| CRGL35 | 35 | -35.00, Z 43.00 to 46.50 | -34.50, Z 7.50 to 42.50 | 35.00, Z 8.00 to 46.50 |
| CRGL55 | 50 | -50.00, Z 62.71 to 67.81 | -49.28, Z 10.94 to 61.98 | 50.00, Z 11.67 to 67.81 |
| CRGW15 | 23.5 | -23.50, Z 18.00 to 23.10 | -23.27, Z 9.23 to 17.75 | 23.50, Z 9.48 to 23.10 |
| CRGW35 | 50 | -50.00, Z 36.00 to 46.20 | -49.50, Z 18.46 to 35.50 | 50.00, Z 18.96 to 46.20 |
| CRGW65 | 85 | -85.00, Z 67.50 to 86.63 | -84.15, Z 34.61 to 66.56 | 85.00, Z 35.55 to 86.63 |

Below T (size 35: Z=43 on p.183, 36 on pp.184 and 185) the right wall stays at W/2 on
all three pages. Only the left wall steps in: by 0.00714 W (CRGH), 0.00715 W (CRGL)
and 0.005 W (CRGW). A second line 0.5 mm inside the right wall on pp.183 and 184
belongs to the end cap: it runs into the cap's own corner at Z=45.7.

Bottom chamfers of CRGH and CRGL at size 35: on the right from (33.50, 6.50) to
(35.00, 8.00), on the left from (-33.50, 6.50) to (-34.50, 7.50). Both start 33.5 mm
from the center plane and lie on the same mirrored line; the left one ends earlier,
at the inset wall. `data/corners.csv` holds the right one as `wing_y_ratio` (per W) and
`wing_z_ratio` (per H). The bottom stays at printed H1.

Until version 0.2.0 the CRGH and CRGL right wall was 0.007 W inside W/2, a value no
page shows, and both bottom chamfers were 0.007 W wide. Blocks saved with those
versions keep that outline (README, "Shape revisions").

Left and right are as seen from the grease nipple end. The nipple of the model is at
-X, so the left side is +Y and the right side -Y in the model; the negative values of
this table are drawing coordinates. Since 0.2.0 the model has each side as drawn, and
the left flange underside chamfer of CRGW ends at the set-in wall (Z=18.46 at size 35,
12.0 x 12.0); the right one ends at Z=18.96. Blocks saved with earlier versions have
the sides the other way round.

The left step is a slope on all three pages: from W/2 down and in to the set-in wall, as
high as it is wide (size 35: 0.5 by 0.5). On CRGH and CRGW it starts at T (Z=43 and 36) and
ends 0.5 below (Z=42.5 and 35.5); on CRGL it lies at Z=43 to 42.5. `data/left-step.csv`
holds its top and height; the width is `side_inset_ratio`.

**T on p.184.** The T dimension line of CRGL is 18 mm long at size 35 (Z=30 to 48) and its
lower extension line starts at a plain point of the left wall. The printed T is 12 mm
(Z=36), where neither side has an edge. The left step is at Z=42.5 to 43. With the right
wall flush, nothing on a CRGL block lies at T, so T is a declared gap there. Up to 0.1.0
the check read it from the step in the right wall, which the drawing does not have.

## Center-row holes of CRGW35 (p.185)

Hidden lines, 0.25 pt, in mm at W=100, H=48:

| Feature | Reading |
| --- | --- |
| Thread, major diameter | Y -5.000125 and 4.999726 (M10), down to Z=40.200161 |
| Pocket ceiling | Z=40.200161, from Y -6.999935 to 6.999835 |
| Pocket walls | Y -7.000234 and 6.999835, Z 40.200161 to 32.200211 |
| Line below the pocket | Z=32.200211, from Y -7.500711 to 7.499613 |
| Channel roof | Z=31.099900 |

The thread is 48 - 40.2 = 7.8 mm deep and the pocket has a diameter of 14 mm. T = 12 mm
(Z=36) is the step on the left side of the block; no line of the hole ends there. The
drawing does not show what lies between the line at Z=32.2 and the roof 1.1 mm below, so
the model opens the pocket into the channel. CRGW35HC has the same W and H and the same
drawing. The other CRGW sizes have no drawing at their own scale: their center depth is
unknown and stays at T.

## Local steel steps (size 35)

Read with pypdf vectors only from the cited cached PDF. The proof hook's
printed-datum registration is unchanged: W/H for blocks, WR/HR for the rail,
center Y=0 and base Z=0, with independent axis scales. These paths connect
to the steel perimeter, rather than the separate seal or end-plate strokes.
They therefore change the recipe; no proof filter excludes them.

On p.183, CRGH's top flats run from |Y|=7.400 to 17.000 at Z=54.500,
with 0.500 mm diagonal transitions to the H=55 shoulders and center land.
Page 184 repeats those flats at Z=47.500 under H=48. Normalize horizontal
coordinates by W=70 and depth by the corresponding printed H (steps.csv).
CRGL's left wall is Y=-34.499494. Its upper transition runs from
(-35,43.000331) to (-34.499890,42.500512). This is a local shoulder,
independent of printed T=12; the reader retains T for the mounting holes.
(The T dimension line on p.184 is drawn about 18 mm long and ends at no
edge of the block, so T is taken from the table, not the drawing.)
Normalize these drops by H=48 and the side inset by W=70.

The p.183 rail perimeter has twin base flats between |Y|=3.7493 and 8.2497
at Z=0.497062, with transitions to Z=0 at |Y|=3.2496 and 8.7495.
Normalize Y by WR=34 and Z by HR=30.2. The small central curved base
mark remains unmodeled. The existing raceway lips and channel are unchanged.
All new values are drawn-only, not printed dimensions or tolerances.

## CRGW roof and upper flats

The p.185 vector roof joined to the channel flanks runs from
(15.806802, 31.099900) to (-15.806902, 31.099900) mm at size 35.
The separate horizontal line at Z=29.999988 is not the joined roof.
The roof now adds 0.6/30.2 times HR to the shared offset channel.
The top also has two local flats at Z=47.500221, between approximately
|Y|=10.5 and 29.5 mm, with shoulders at |Y|=10 and 30 mm, Z=48.
These drawn-only flats use data/steps.csv ratios, scaled with W and H.
Printed envelopes and rail geometry remain unchanged.
