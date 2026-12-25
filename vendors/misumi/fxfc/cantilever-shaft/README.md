# MISUMI flanged cantilever shafts, with threaded end

Round flange: FXFC, PFXFC, SFXFC, No. 6 to 50, with 6A, 8A and 10A.
From the 2019 US catalog, pp.934-935.

Code: `<type><No.>-<Y>-F<F>-M<size>|-MSC<size>[-YKC][-APC]`.
Examples: `PFXFC10-20-F40-MSC10-APC`, `FXFC20-30-F45-M12`.

## What is drawn

x = 0 is the mount face of the flange. The flange H is T thick; the boss V runs from it to the shoulder at Y, measured from the mount face.
The shaft D runs F further to the end thread, which is M x 1.5 long with its undercut. With D = M there is no undercut.

The mounting holes are tapped m1 over the bore d2 from the mount face, with the counterbore d1, h deep, open to the shaft side.
There are four on the P.C.D., on the Y and Z axes.
In the end views the counterbores are full circles, so they open towards the shaft. APC adds the plain pilot to -X, 5 long with C0.5.

- Printed and checked: D, V, H, T, m1, d1, d2, h, P.C.D., Y, F, the thread and its length, g and f within their ranges, the APC pilot.
- Refused: SFXFC in No. 35, 40 and 50, where the page shows a dash; fine thread M4, M5, M16 and M24, because the page prints no fine pitch or no undercut for them; M15 and M25 without `MSC`;
  every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
