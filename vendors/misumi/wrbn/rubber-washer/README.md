# MISUMI rubber washers

`misumi.wrbn.rubber-washer` 0.1.0: flat rubber washers and discs in nine rubbers. Source: MISUMI FA catalog 2019 US, p.2572. Every data row in `data/` cites it. Not
made, endorsed or checked by MISUMI.

## Codes

- Selectable, `<type><D>-<V>-<T>`: `WUNS20-10-5`. Types WRBN, WRBC, WRBP, WUNS, WRBS, WRBA, WRBF, WRBR, WRBW; with an A at the end (`WRBNA20-10-5`) one face carries an adhesive film.
- Configurable, `<type>-D<D>-V<V>-T<T>`: `FWUNS-D19-V3-T5`. The same nine types with an F in front. V0 is a disc without a hole.

The material, hardness and color of each type are in `data/types.csv`. Configurable sizes, all in 1 mm steps: D 6 to 100; V 2 to 39 for D up to 45, 10 to 70 up to
80, 20 to 80 above, and at most D - 6 (so D 6 and 7 have no hole); T 1 to 10. A code that is not offered is refused with the reason, in the same words from
SolidCraft and from the checker.

## What is modeled

One body on the X axis, a flat face at x = 0.

- **Printed and checked:** D, V and T, all nominal.
- **Left out:** the adhesive film of the types that end in A. The page prints it as 0.14 to 0.2 mm thick, outside T.
