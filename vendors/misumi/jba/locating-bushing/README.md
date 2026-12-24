# MISUMI bushings for locating pins, straight and flanged

`misumi.jba.locating-bushing` 0.1.0. Press-fit bushings that take a locating pin, from the MISUMI FA catalog 2019 US: stock straight (p.1680),
configurable straight (p.1681), stock flanged (p.1682) and configurable flanged (p.1683). Every data row in `data/` cites the page.
Not made, endorsed or checked by MISUMI.

## Codes

As the part number examples print them:

- Stock: `<type><d>-<L>`, for example `JBAC12-10` (bore 12, 10 mm long) or `JBH5-8` (flanged, bore 5, 8 mm below the flange).
- Configurable: `<type><D>-P<P>-L<L>`, for example `JBAF10-P4.00-L8.5` (outside diameter 10, bore 4.00, 8.5 mm long).
- Configurable flanged types also take `-RC` (the bore round at both ends) and `-TC<n>` (flange thickness n), for example `JBHFM12-P8.00-L12.0-RC`.

| Types, straight | Types, flanged | Fit of D | Material |
| --- | --- | --- | --- |
| `JBA`, `JBAN`, `JBAC` | `JBH`, `JBHN`, `JBHC` | p6 | O1 tool steel, the same nickel plated, 440C or 420 stainless steel |
| `JBAM`, `JBAMN`, `JBAMC` | `JBHM`, `JBHMN`, `JBHMC` | m6 | the same |
| thin wall `JBAUP`, `JBAUNP`, `JBAUCP` | `JBHUP`, `JBHUNP`, `JBHUCP` | p6 | 52100 or O1 steel, the same nickel plated, 440C or 420 stainless steel |
| thin wall `JBAU`, `JBAUN`, `JBAUC` | `JBHU`, `JBHUN`, `JBHUC` | m6 | the same |
| `JBAF`, `JBAFB`, `JBAFM`, `JBAFS`, `JBAFC` | `JBHF`, `JBHFB`, `JBHFM`, `JBHFS`, `JBHFC` | m6; with P at the end p6, with H h7 | O1 tool steel (plain, black oxide, nickel plated), 304, 440C or 420 stainless steel |

Stock sizes: bore d 2 to 25 (thin wall 3 to 25) in the lengths printed for the size. Configurable sizes: D 5 to 35 in 1 mm steps, P in 0.01 mm and L in
0.1 mm steps inside the ranges printed for D, with L (flanged: L + T) at most P x 2.5 up to P 3.59 and P x 3.0 from P 3.60.

A refused code says why, in the same words from SolidCraft and from the checker, and names the type that is offered when there is one:

- a length marked * in `JBAMC`, `JBAUN`, `JBHMC` or `JBHUC`; d 2 or d 13 in the types whose column has a dash on p.1682;
- `RS` (adhesive grooves, p.1681): the page prints where the grooves are, not their width and depth;
- `JBAFH`, `JBAFBH`, `JBAFMH`, `JBAFSH` and `JBAFCH` with D 12 and P 7.99: the printed R 2.0 leaves no end face there;
- `JBHUF` types: only an older edition of p.1683 has them. The matching `JBHF` type is named when it has the size.

## What is modeled

A bushing along the X axis. The end where the locating pin goes in looks to -X and has the bore round R. A straight bushing runs from x = 0 to L. A flanged one has
the back face of its flange at x = 0, the flange from -T to 0 and the barrel from 0 to L.

- Bore, outside diameter, guide part and groove are drawn at the middle of their printed limits; L, H, T and R at their nominal values.
- Stock types: the lead-in at the plain end, 1.5 mm long at 10 degrees.
- Configurable types: the guide part at the plain end (D -0.03/-0.05). The pages print 1 to 3 mm for its length; it is drawn 1 mm long, a choice.
- Flanges: C0.5 on the front edge. Configurable flanged types: the groove behind the flange, 1.0 mm wide.
- `RC` with D 12 and P 7.96 or more: the round is wider than the wall at the guide part, so it runs out into it and the plain end is an edge. L is then up to
  0.02 mm short, inside its printed 0/-0.3.
- `JBAF` types with D 12 and P 8.00 or more: p.1681 prints only "R 2 or less" there. R is drawn at 1.5 mm, a choice.

Not modeled: the undercut behind the flange of the stock flanged types, which p.1682 draws without a size; concentricity, surface roughness, material,
surface treatment and hardness.
