# MISUMI hexagonal rods

`misumi.rdrc.hexagonal-rod` 0.1.0: hexagonal bars cut to length and, if ordered, with a tapped hole in one or both ends. Source: MISUMI FA catalog 2019 US,
p.2496. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><B>-<L>`, for example `RDRC10-300`. `-MC<M>` at the end taps one end, `-WMC<M>` both: `RDRC19-535-MC8`. L is in 1 mm steps.

| Type | Material |
| --- | --- |
| RDRC | 1045 carbon steel or equivalent |
| RDRF, RDRS | 303, 304 stainless steel |
| RDRG | C 36000 brass |
| RDRA | 2011 aluminum alloy |

| B | L |
| --- | --- |
| 6, 7, 8 | 15 to 400 |
| 10, 12, 13 | 25 to 600 |
| 14, 17, 19 | 35 to 800 |
| 24, 27, 30, 32 | 65 to 1000 |

A code the catalog does not offer is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body along the X axis, the left end at x = 0, two flats facing Y as in the end view.

- **Printed and checked:** L, B across flats, the thread size, its depth of M x 2 and the end it is in. MC is in the left end, as drawn. When L is at most
  M x 2 (MC) or M x 4 (WMC), the tap goes through, as the page says. (C), the width across corners, is a printed reference.
- **Left out:** the beveled corners at both ends, drawn without a size.
- **Chosen:** the tap drill, which the page does not print, and the flat end of the pilot hole at the thread depth.
