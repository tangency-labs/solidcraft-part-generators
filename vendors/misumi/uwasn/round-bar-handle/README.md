# MISUMI round bar handles

`misumi.uwasn.round-bar-handle` 0.2.0: handles bent from a 10 mm round bar or a 12 by 8 oval bar, from the MISUMI FA catalog 2019 US, pp.3240 and 3241. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><L>`, for example `UWASN110`.

| Types | Fixing | L |
| --- | --- | --- |
| `UGFN` (rubber) | M4 threads in the leg ends | 40, 53, 70 |
| `UWASN`, `UWASNB`, `UWANSS` | a tab with a 5.5 hole under each leg | 110, 120, 125, 160, 200, 250 |
| `USAST`, `USASTS` (oval grip) | a tab with a 5.5 hole under each leg | 110, 120, 125, 160, 200, 250 |
| `UWANG`, `UWANSG` | a turnable pedestal under each leg, M5 threads | 80, 100, 110, 120, 125, 160, 200, 250 |

## What is modeled

The legs lie along X, symmetric about x = 0; z = 0 is the mounting face and the grip is toward +Z.

- **Printed and checked:** the bar diameter, L, L1, L2, P, the grip height or clearance, the tabs' width, thickness and holes, the
  pedestals' length, width, thickness, holes and countersink diameters, the threads with their depth, and for the oval grip the 12 by 8 section, R11 and the 32 and 40 heights.
- **Scaled or assumed (appearance, approximate):** the bend radius, the tab corner radius, the corners of the oval section (inside the printed 12 by 8), the pedestal ends and countersink angle.
- **Not offered:** UPFN, HHDS and TSPF from the same pages: their grip outline is not printed.
