# MISUMI large head locating pins, threaded shank

`misumi.jpn.locating-pin` 0.1.0, from the MISUMI FA catalog 2019 US, pp.1548 and 1549. Every data row in `data/` cites it. Not made, endorsed or checked
by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPNBB3-3.5` | JPN, SJPN, CJPN | P from the printed list; L, B and ML fixed by D |
| `JPNA3-5.20`, `JPND3-5.20` | JPN, GJPN, SJPN, HJPN, CJPN | P in 0.01 steps; L, B and ML fixed by D |
| `FPNA5-P6.00-L5-B4.0` | FPN, GFPN, BFPN, SFPN, HFPN, CFPN | P, L and B in the printed ranges; ML fixed by D |
| `FPNLA8-P9.51-L8-B4.0-ML8` | FPNL, GFPNL, SFPNL, CFPNL | P, L, B and ML in the printed ranges |

A and BB are round heads, D the diamond head. The page offers no diamond for HJPN, CJPN, BFPN and CFPNL.

`-SC` with a whole width, for example `FPNA8-P11.00-L5-B12.0-SC9`, adds wrench flats to a round head: from P-3 to P-1, at least D, 10 mm long from the
shoulder. It is made for B over 11 only. `-LAC` and `-NNC` are refused: the wrench hole diameter and the size of the relief are not printed.

## What is modeled

The pin lies on the X axis, threaded end at x = 0. ML ends where the thread ends, L ends at the shoulder, B ends where the 15 degree taper starts and m ends
at the flat tip, so the pin is ML + L + B + m long. Diamond lands face +Z and -Z, wrench flats +Y and -Y.

- **Printed and checked:** D, P, L, B, ML, m, the taper, W and the flats of the diamond, the wrench flats, the thread and its length.
- **Thread length:** ML, less two pitches when L is under two pitches: the page counts the incomplete thread in ML there.
- **Not drawn, no size printed:** the relief at the shoulder, the end chamfer, the center holes, the identification groove, the incomplete thread.
