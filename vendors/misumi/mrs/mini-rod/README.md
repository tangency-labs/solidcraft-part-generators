# MISUMI mini rods

`misumi.mrs.mini-rod` 0.1.0: thin ground rods, D 0.5 to 5 mm, if ordered with a tapered point. Source: MISUMI FA catalog 2019 US, p.2493. Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`: `MRS1.2-60.0`. D and L are in 0.1 mm steps and written with one decimal; `MRS2-60` is read as `MRS2.0-60.0`. `-AC<length>` at the end puts a
taper of 15 degrees a side on one end: `MRS1.2-60.0-AC1.0`.

| Type | Material | Surface |
| --- | --- | --- |
| MRS, MRSB, MRSM | M2 tool steel | none, black oxide, electroless nickel plating |
| MRSK, MRSD, MRSF | W1-9 hardened, D2, P/M high-speed steel | none |
| MRSS, MRSG | 440C, 304 stainless steel | none |
| MRSC | C 36000 brass, low cadmium | none |

L starts at 5 mm and ends at 50 (D up to 1.1), 60 (1.3), 70 (1.4), 75 (1.5), 80 (1.7), 90 (1.9), 100 (2.9) or 150 mm (5.0). AC is 0.5 mm or more, and the tip must keep a
diameter of 0.2 mm. A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body along the X axis, the left end at x = 0.

- **Printed and checked:** D, L, AC and its angle. The taper is on the left end, as drawn.
- **Left out:** the deburred edges, for which no size is printed.
- **Refused besides:** an AC as long as the rod or longer. The page has no rule for it, but its drawing shows a straight part.
