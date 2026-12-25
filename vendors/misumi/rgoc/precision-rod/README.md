# MISUMI precision rods

`misumi.rgoc.precision-rod` 0.1.0: round rods with a ground outside, cut to length, chamfered on both ends and, if ordered, tapped. Source: MISUMI FA catalog
2019 US, p.2492. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `RGOC15-700`. `-MC<M>` at the end taps one end, `-WMC<M>` both: `RGOC20-535-MC8`. `-LKC` asks for L within 0.05 mm; the shape
is the same. L is in 1 mm steps.

| Type | Material | Tolerance of D |
| --- | --- | --- |
| RGOC, RGOB, RGOM | 1045 carbon steel: plain, black oxide, nickel plated | h7 |
| RGOF, RGOS | 303, 304 stainless steel | h7 |
| RGOCG, RGOFG | 1045 carbon steel, 303 stainless steel | g6 |

D is 3 to 20 in 1 mm steps, 25 or 30. L is 10 to 250 mm up to D 5, to 500 up to D 10, to 750 up to D 15, to 900 for D 16, and 20 to 1000 above. Tapped ends are
printed from D 6. A code the catalog does not offer is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body along the X axis, the left end at x = 0.

- **Printed and checked:** L, D, the chamfer C on both ends (0.5 mm up to D 16, 1 mm above), the thread size, its depth of M x 2 and the end it is in. MC is in
  the left end, as drawn. When L is at most M x 2 (MC) or M x 4 (WMC), the tap goes through, as the page says.
- **Chosen:** the tap drill, which the page does not print, and the flat end of the pilot hole at the thread depth.
- **Not modeled:** the tolerances of D (h7, g6) and L; both are drawn at their nominal value.
