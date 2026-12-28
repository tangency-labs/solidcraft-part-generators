# MISUMI SFHKR h7 straight keyway shafts

Draft catalog implementation from the 2019 US catalog, pp.856-857, with common details on p.853. No vendor CAD was used.

Lengths follow the ordering tables; the availability grids on pp.857 and 861 are coarser.

The shaft axis is +X, left end x=0, keyway on +Z. One closed keyway is offered for the printed diameters and length ranges, in the four material/finish types where sold. Codes use `SFHKR<D>-<L>-KA<KA>-A<A>`.

D and b use the midpoint of their printed tolerance limits, t its nominal value. A includes the rounded ends. The root radius is a chosen midpoint within the printed interval, a declared GAP. No drawing scaling is used. Root fillet topology has not been built or verified.

The closed keyway stays clear of both end chamfers.

Refused: additional or end-open keyways, touching grooves or end bevels, all alterations, unknown sizes, unavailable stainless sizes, wrong increments, and codes outside each printed range. D8 and D10 are offered at h7 limits 0 / -0.015 mm. The p.856 cell prints 0 / 0.015 with the minus sign missing; the same h7 sizes on pp.858 and 860 print 0 / -0.015.

Nothing has been built in SolidCraft. Checks, preview, proof and an independent page reading (including review.toml hole census) remain outstanding. The checker reads data/ independently of the reader tables and measures feature locations, walls, floor and both end bevels. Material, finish, surface roughness and production accuracy are not checked.

Not made, endorsed or checked by MISUMI.
