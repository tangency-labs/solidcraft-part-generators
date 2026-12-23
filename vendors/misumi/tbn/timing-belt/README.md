# MISUMI TBN and TUN timing belts, MXL, XL, L and H

`misumi.tbn.timing-belt` 0.1.0: the endless belts of pp.1434 and 1435 of MISUMI's 2019 US catalog. `TBN` is chloroprene rubber, `TUN`
polyurethane. Every data row in `data/` cites its source. Not made, endorsed or checked by MISUMI.

## Codes

`<TBN|TUN><belt number><type>-<width code>`, for example `TBN210MXL-025` or `TUN210L-050`. The catalog prints the three fields apart
(`TBN 210MXL 025`); the hyphen is this generator's spelling. For MXL the belt number is the number of teeth; for XL, L and H it is a
nominal length in tenths of an inch.

| Type | Pitch | H rubber / polyurethane | TBN widths | TUN widths |
| --- | --- | --- | --- | --- |
| MXL | 2.032 | 1.11 / 1.22 | 019, 025, 037, 050 | 025, 037 |
| XL | 5.08 | 2.27 | 025, 037, 050 | 025, 031, 037, 050 |
| L | 9.525 | 3.61 | 050, 075, 100, 150 | 050, 075, 100 |
| H | 12.7 | 4.59 | 075, 100, 150, 200 | none |

A code is accepted where the page prints a dot for that belt and width: 1635 codes. Everything else is refused with the reason and, where
there is one, the nearest belt number on each side that has the width. Left out although partly printed:

- `TBN194XL-050`, `TBN196XL-050`, `TBN198XL-050`, `TBN200XL-050`: the cell shows a dot and a dash.
- XL with the width code `019`: the column has dots, but the XL table prints no width in mm for it (4.8 mm stands beside the MXL table only).

Two belts are offered with a length that is not the printed one:

| Belt | Drawn (teeth x pitch) | Printed |
| --- | --- | --- |
| `TBN487MXL` | 989.584 mm (487 teeth, the belt number) | 989.56 mm |
| `TBN240H` | 609.6 mm (48 teeth; belt number 240 = 24.0 in) | 609.50 mm |

## What is modeled

A straight solid strip along X from 0 to the printed belt circumference length (the core wire length), the total thickness H along Y and
the nominal width along Z, as the 2GT belts are drawn.

- **Printed and checked:** the length, H, the width and that the length is the printed teeth count times the pitch.
- **Not modeled:** the teeth (h, 2θ, Lr, Rr, Ra are printed), the core wire, the loop around pulleys, materials and mass.
