# MISUMI rods

`misumi.rdoc.rod` 0.1.0: plain round rods cut to length, with a chamfer on both ends and, if ordered, a tapped hole in one or both ends. Source: MISUMI
FA catalog 2019 US, pp.2490 and 2491. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `RDOC15-700`; for FRDOC and FRDOS `<type>-D<D>-L<L>`, for example `FRDOC-D11-L113`. `-MC<M>` at the end taps one end,
`-WMC<M>` both: `RDOC20-535-MC8`. L is in 1 mm steps.

| Types | Material | D |
| --- | --- | --- |
| RDOC, RDOB, RDOM | 1045 carbon steel: plain, black oxide, nickel plated | 3 to 30, RDOC and RDOB also 35, 40, 50, RDOC also 60 |
| RDSS, RDSSB, RDSSM | 1018 carbon steel: plain, black oxide, nickel plated | 3 to 30 |
| RD435S | 4137 alloy steel | 4 to 20 |
| RDOF, RDOS, RDOH | 303, 304, 316 stainless steel | 3 to 30, RDOF and RDOS also 50, 60, 80 |
| RDOA, RDOK, RD52A | 2017, 5056, 5052 aluminum alloy | 3 to 30; RD52A 5 to 20 without 13 |
| RDOG, RDOT | C 36000 brass, titanium class 2 | 3 to 30; RDOT 3 to 6 |
| FRDOC, FRDOS | 1045 carbon steel, 304 stainless steel | 6 to 30 in 1 mm steps |

The listed diameters up to 30 are 3, 4, 5, 6, 8, 10, 12, 13, 15, 16, 18, 20, 25 and 30. The longest L depends on D: 250 mm up to D 5, 500 up to 10, 750 up to
15, 900 up to 17, 1000 up to 60, 200 for 80. Tapped ends are printed for D 6 to 30. A code the catalog does not offer is refused with the reason, in the
same words from SolidCraft and from the checker.

## What is modeled

One body along the X axis, the left end at x = 0.

- **Printed and checked:** L, D, the chamfer C on both ends (0.5 mm up to D 16, 1 mm above), the thread size, its depth of M x 2 and the end it is in. MC is in
  the left end, as drawn. When L is at most M x 2 (MC) or M x 4 (WMC), the tap goes through, as the page says.
- **Chosen:** the tap drill, which the page does not print, and the flat end of the pilot hole at the thread depth.
- **Not modeled:** the tolerances of D and L; both are drawn at their nominal value.
