# MISUMI SFGKRR g6 grooved keyway shafts

Draft catalog implementation from the 2019 US catalog, pp.860-861, with common details on p.853. No vendor CAD was used.

Lengths follow the ordering tables; the availability grids on pp.857 and 861 are coarser.

The shaft axis is +X, left end x=0, keyway on +Z. One closed keyway is offered for the printed diameters and length ranges, in the four material/finish types where sold. Codes use `SFGKRR<D>-<L>-F<F>-S<S>-KA<KA>-A<A>`.

D and b use the midpoint of their printed tolerance limits, t its nominal value. A includes the rounded ends. The root radius is a chosen midpoint within the printed interval, a declared GAP. No drawing scaling is used. Root fillet topology has not been built or verified.

F ends at the right wall of the left groove and S at the left wall of the right groove; groove widths extend outward toward the respective shaft ends. Groove root diameters and widths use p.853 common details, at nominal values. The supplied retaining-ring variants are refused.

Refused: additional or end-open keyways, touching grooves or end bevels, all alterations, unknown sizes, unavailable stainless sizes, wrong increments, and codes outside each printed range. D6 is offered at g6 limits -0.004 / -0.012 mm from p.858. The p.861 cell prints 0.004 / -0.012; the p.858 common table prints -0.004 / -0.012 for the same class and size.

Nothing has been built in SolidCraft. Checks, preview, proof and an independent page reading (including review.toml hole census) remain outstanding. The checker reads data/ independently of the reader tables and measures feature locations, walls, floor and both end bevels. Material, finish, surface roughness and production accuracy are not checked.

Not made, endorsed or checked by MISUMI.
