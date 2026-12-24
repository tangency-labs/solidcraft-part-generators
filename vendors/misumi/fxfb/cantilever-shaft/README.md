# MISUMI flanged cantilever shafts, with tapped end

Round flange: FXFB, PFXFB, SFXFB, No. 6 to 50, with 6A, 8A and 10A.
Compact flange: FXEB, PFXEB, SFXEB, No. 6 to 50, without the A sizes.
From the 2019 US catalog, pp.934-935.

Code: `<type><No.>-<Y>-F<F>-M<size>[-YKC][-APC]`.
Examples: `FXFB10-30-F40-M4`, `SFXEB20-30-F45-M10-APC`.

## What is drawn

x = 0 is the mount face of the flange. The flange H is T thick; the boss V runs from it to the shoulder at Y, measured from the mount face.
The shaft D runs F further to its end face, where the tapped hole M opens, M x 2 deep. The hole is dashed in the side view, opening on
the right.

The mounting holes are tapped m1 over the bore d2 from the mount face, with the counterbore d1, h deep, open to the shaft side.
The round flange has four on the P.C.D., on the Y and Z axes; the compact flange has two, A apart on the Z axis, and its two flats W are across Y.
In the end views the counterbores are full circles, so they open towards the shaft. APC adds the plain pilot to -X, 5 long with C0.5.

- Printed and checked: D, V, H, T, m1, d1, d2, h, P.C.D., W, A, Y, F, the thread M and its depth, the APC pilot.
- **Appearance only:** the tap drill bore of the end hole and its flat bottom.
- Refused: SFXFB in No. 35, 40 and 50, where the page shows a dash; an end hole that would go through the part (M x 2 not less than Y + F), because the page does not say what is made then;
  every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
