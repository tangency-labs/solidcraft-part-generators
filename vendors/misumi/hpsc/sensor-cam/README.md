# MISUMI photo sensor cams, HPSC

`misumi.hpsc.sensor-cam` 0.1.0: aluminum discs with a hub that interrupt a photo sensor once per turn. Source: MISUMI FA catalog 2019 US, p.2168. Every data row in `data/`
cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<P>`, for example `HPSC40-6.35`; the types with an open sector add the angle: `HPSCZ50-9.5-180`.

| Type | Disc | Surface |
| --- | --- | --- |
| HPSCN, HPSCWN | solid | black, clear anodize |
| HPSC, HPSCW | one slit, S wide and C deep | black, clear anodize |
| HPSCZ, HPSCWZ | open sector of Z degrees, 10 to 350 in whole degrees | black, clear anodize |

| D | P with M3 set screws | P with M4 set screws | A | B | C | S |
| --- | --- | --- | --- | --- | --- | --- |
| 28 | 5, 6, 8 | - | 5.5 | 14 | 6.5 | 1.5 |
| 32 | 3, 4, 5, 6, 6.35, 8 | - | 5.5 | 14 | 8.5 | 1.5 |
| 40 | 3, 4, 5, 6, 6.35, 8 | 9.5, 10, 12 | 5.5 | 20 | 8.5 | 2 |
| 45 | 5, 6, 8 | 10, 12, 15 | 7.5 | 25 | 8.5 | 2.5 |
| 50 | 4, 5, 6, 6.35, 8 | 9.5, 10, 12, 15 | 7.5 | 25 | 8.5 | 2.5 |
| 60 | - | 6, 6.35, 8, 9.5, 10, 12, 15 | 7.5 | 30 | 8.5 | 2.5 |

Refused with the reason: every D, P or Z the page does not print, an angle on a type without a sector, and the alterations SC, PC and NC. The other cams of
p.2169 (HPJC, HPSCC, PSC, PSCH, HPSCA) are not part of this generator.

## What is modeled

The axis is X. x = 0 is the free face of the disc, the hub points to positive X. Seen from the hub with Z up, as on the page, the slit is at the top, the
sector starts at the top and runs to the left, and the set screw holes are at the bottom and on the right.

- **Printed and checked:** D, t 1.5, B, A, the slit with S and C, the angle Z, both threads and their place, A/2 from the end of the hub.
- **Drawn at the middle of its limits:** the shaft bore, P + 0.035 mm (printed +0.01 to +0.06).
- **Drawn, not printed:** the quarter turn between the set screws, and their place against the slit, which the page says is not fixed.
- **Estimated and never checked:** the tap drills, 2.5 mm for M3 and 3.3 mm for M4.
- **Left out:** the set screws (accessories) and edge breaks.
