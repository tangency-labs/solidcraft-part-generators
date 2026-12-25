# MISUMI washers for coil springs

`misumi.spgcc.spring-washer` 0.1.0: flanged washers that center a coil spring, with a plain bore or tapped. Source: MISUMI FA catalog 2019 US, pp.2546 and 2547.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

- Plain bore, `<type><H>-<D>-<N>`: `SPGCS20-9-6`. SPGCC (1045 steel, black oxide), SPGCS (304 stainless), SPGCJ and SPGCK (polyacetal, white and black),
  SPGCM and SPGCW (MC nylon, blue and ivory).
- Tapped, `<type><H>-<D>-<M>`: `SPGMC20-16-6`. SPGMC and SPGMS have two flats on the flange, SPGRC and SPGRS a knurled flange; C is 1045 steel with
  black oxide, S is 304 stainless.

H is the flange, D the hub in 1 mm steps in the range printed for H. D - N or D - M must be at least 3 mm, as the page asks. A code that is not offered
is refused with the reason, in the same words from SolidCraft and from the checker. The page's second example, `SPGCC-6-3`, has no H and is refused: write
`SPGCC8-6-3` or `SPGCC10-6-3`.

## What is modeled

One body along the X axis, the free end of the hub at x = 0, the flange at the right.

- **Printed and checked:** H, D, N or M, L, T, B across the two flats, and C1 on the free end of the hub. H, D and N are drawn at the middle of their
  printed limits (H and D 0/-0.2, N +0.1/+0.3). The thread runs through the whole part.
- **Left out:** the corner between hub and flange (printed "R0.5 or less") and the knurling, whose pitch is not printed.
- **Chosen:** the tap drill, which the page does not print.
