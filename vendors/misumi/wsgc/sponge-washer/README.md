# MISUMI sponge washers

`misumi.wsgc.sponge-washer` 0.1.0: flat washers and discs of six rubber sponges. Source: MISUMI FA catalog 2019 US, p.2573. Every data row in `data/` cites it.
Not made, endorsed or checked by MISUMI.

## Codes

- Selectable, `<type><D>-<V>-<T>`: `WSGC20-10-5`. Types WSGC, WSGP, WSGB, WSEA, WSGA, WSGF.
- Configurable, `<type><T>-D<D>-V<V>`: `WSGNA3-D12-V6`. Types WSGNC, WSGNP, WSGNB, WSEPA, WSGNA, WSGNF. V0 is a disc without a hole. Note that the thickness stands
  right after the type.

An A more at the end of a type (`WSGPA15-6-5`, `WSGNAA3-D12-V6`) means that one face carries an adhesive film. The material, hardness and color of each type are in
`data/types.csv`.

Configurable sizes: T 3, 5, 8 or 10 (WSGNF and WSGNFA 2, 3, 5 or 10); D 10 to 100 in 1 mm steps, for T 10 from 21 (WSGNF and WSGNFA from 41); V 5 to 80, at least
5 mm less than D up to D 40 and 8 mm less above. A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body on the X axis, a flat face at x = 0.

- **Printed and checked:** D, V and T, all nominal.
- **Not drawn as a layer:** the adhesive film. The page prints it as 0.14 to 0.2 mm thick and measures T over it, so the body has the full thickness.
