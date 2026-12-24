# MISUMI configurable L blocks with side holes

`misumi.alb33.side-hole-block` 0.1.0: L blocks ordered with free leg lengths and thickness, a row of three or four holes in each leg, one of the rows drilled from the side.
Source: MISUMI FA catalog 2019 US, pp.1895 to 1898. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><W>-T<T>-A<A>-B<B>-<hole>-<dowel hole>-<hole A>-<dowel hole A>`, for example `SALB33HS25-T17-A74-B62-M8-D8F-MA8-DA8F`. The last two belong to the upright leg.

| Type | Holes per leg | Base holes | Upright holes | A | B | Page |
| --- | --- | --- | --- | --- | --- | --- |
| `ALB33HS`, `SALB33HS` | 3 | across W | through T | 65 to 120 | 50 to 120 | 1895 |
| `ALB33VS`, `SALB33VS` | 3 | through T | across W | 65 to 120 | 65 to 120 | 1896 |
| `ALB44HS`, `SALB44HS` | 4 | across W | through T | 80 to 120 | 65 to 120 | 1897 |
| `ALB44VS`, `SALB44VS` | 4 | through T | across W | 80 to 120 | 80 to 120; 85 to 120 with N9 or N11 | 1898 |

W is 20 or 25, T 10 to 20; T, A and B in 1 mm steps. Holes: `N9`, `N11` (through), `M8`, `M10` (tapped), with an A in the upright leg (`NA9`, `MA10`). Dowel
holes: `D6F`, `D6H`, `D8F`, `D8H` for 6 F7, 6 H6, 8 F7, 8 H6, in the upright leg `DA6F` and so on. ALB is A-36 steel with black oxide, SALB 303/304 stainless steel.

Two printed lengths are refused: B 50 of the 33VS types and B 65 of the 44VS types. The last hole of the base would lie under the upright leg, and the pages
print neither its depth nor its shape there. The printed example `SALB44VS25-T17-A80-B65-M10-D8F-MA8-DA8F` is one of them. Any other size or selection the
page does not print is refused with the printed range or list.

## What is modeled

X runs from the toe of the base to the outer face of the upright leg, Z up from the bottom, Y across the block from its middle.

- **Printed and checked:** W, T, A, B, the 20.0 leg and the chamfer; the place of every hole; the diameter of the through holes; the thread size.
- **Drawn at the middle of the limits:** the dowel holes: 6.016 (6 F7), 6.004 (6 H6), 8.0205 (8 F7) and 8.0045 mm (8 H6).
- **Approximate:** the threads are cosmetic, on an estimated tap drill of 8.5 mm (M10) or 6.8 mm (M8).
- **Left out:** the radius of the inner corner, printed as R 0.50 max.; edge breaks and hole chamfers, which carry no size.
- **Not checked:** general tolerances, surface roughness, material and coating.
