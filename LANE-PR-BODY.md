# misumi.bjs.motor-joint: MISUMI motor joint units for AC servo motors (BJS, BJSM)

Type `BJS8A` and get the joint frame with its pre-installed support unit. Source: MISUMI FA catalog 2019 US, p.811 (the right page of
the spread `2019_US_0810_001.pdf`, the newest file; `_002` does not exist).

## Letters and features (read from the page before the recipe was written)

The screw axis runs along X. x = 0 is the frame face that carries the support unit (screw side), x = B1 the motor face.

| Letter | Its extension lines end at |
| --- | --- |
| B1 | the two end faces of the frame |
| B2 | the screw-side face of the frame and the outer face of the support unit |
| D1 (G7) | the pilot bore of the motor-side wall |
| D2 (G6) | the bore of the screw-side wall that takes the support unit |
| D3 | the screw shoulder at the unit's outer end, and the outside of the collar |
| d | the bearing bore |
| E | the underside of the frame and the screw axis |
| F | the two long side faces of the base |
| H1 | the underside and the top of the end walls |
| H2 | the underside and the top of the base rails |
| J, K | the length and width of the window between the end walls (R5 corners) |
| L | a mounting hole center and the nearer end face (the holes are symmetric: B1 = T1 + 2 L) |
| N | the thickness of each end wall |
| Q | a long side face and the window |
| S | a mounting hole center and the nearer long side face (F = T2 + 2 S) |
| T1, T2 | mounting hole centers along and across the axis |
| W1 | the two sides of the end walls (2-C2 on their top edges) |
| W2 | across the flats of the support unit's flange |
| X1, X2 | unit outer face to bearing, and the bearing pair |
| Y1, Y2 | bearing to nut, and the nut (the loose collar and nut) |
| P.C.D., M2, l | the four motor screws on the diagonals, tapped from the motor face, l deep ("Through" on 12C) |
| d1 | four plain through holes in the base rails; no counterbore is drawn |

One-sided features: the support unit and D2 are on the screw side; D1 and the M2 threads on the motor side; the 56 x 16 counterbore
of BJS20A is in the motor wall, opening toward the screw side; C0.5 is on both edges of D1.

## Decisions

- **No. 15B is refused.** The table prints W1 70 and D1 70, which leaves the motor wall no sides (and the M6 holes 0.2 mm of wall).
  Every other row has W1 = K, and 15B prints K 82. A likely misprint; it is not corrected here.
- **`BJSM` No. 8A, 8B, 10A, 12A are refused** (marked * for BJS only); the refusal names the BJS code.
- The inset of the 56 x 16 counterbore is labeled BJS20A; BJSM20A has the same row and body and gets it too.
- Collar and bearing nut are loose accessories and are not modeled.

## Not guaranteed

- The support unit is its printed envelope and bores only; the flange corners are square (the catalog rounds them), the spigot is
  drawn as long as the wall, and its screws, seals and bearings are not modeled.
- The screw holes for the support unit in the frame, and the wrench relief of No. 20A, have no dimension on the page and are left out.
- Tap drill sizes are ISO coarse; blind holes end flat at the printed depth.

## Checked

- 16 codes (BJS: 10, BJSM: 6); `codes.txt` also holds the refused ones.
- `data/sizes.csv` against the PDF text with `tools/table-check`; J = B1 - 2N, F = K + 2Q = T2 + 2S and B1 = T1 + 2L hold on every row.
- `tools/row-check`: 10 configuration rows, 480 values, no difference.
- Offline, on features calculated from the recipe: every code passes the checker; moved values, swapped letters and the mirror image fail.
- Nothing was built in SolidCraft; check records, preview and proof page come from CI.
