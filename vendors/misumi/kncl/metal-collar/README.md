# MISUMI metal collars

`misumi.kncl.metal-collar` 0.1.0: plain metal sleeves used as spacers, in 35 types. Source: MISUMI FA catalog 2019 US, pp.2324 and 2325 (file
2019_US_2324_002). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example | Sizes |
| --- | --- | --- | --- |
| `KNCLB`, `KNCLM`, `KNCLSS` | `<type><V>-<D>-<L>` | `KNCLB3-5-10` | 62 V-D pairs, L 10, 12, 15, 20, 25, 30 or 35 |
| `NCLC`, `NCLB`, `NCLM`, `NCLA`, `NCLSS` (standard), `ACSC`, `ABSC`, `AMSC`, `AASC`, `SASC` (precision) | the same | `NCLB3-5-10.5` | 97 V-D pairs, L in 0.1 mm steps |
| hardened: `NCLCH`, `NCLBH`, `NCLMH`, `NCLSSH` (standard), `ASH`, `ASC`, `PASC`, `SASCH` (precision) | `<type>-V<V>-D<D>-L<L>` | `NCLCH-V6-D12-L25.5` | the same 97 pairs |
| hardened, free sizes: `FNCLCH`, `FNCLBH`, `FNCLMH`, `FNCSK`, `FNCSKB`, `FNCSKM`, `FNCLSH` (standard), `FAS`, `FASC`, `FPASC`, `FASK`, `FASKB`, `FASKM`, `FSASCH` (precision) | the same | `FNCLCH-V10.5-D19.5-L50.5` | V 2, 2.6, 3 to 90; D 4 to 100; L 10 to 100 |

V is the bore, D the outer diameter, L the length. L goes to 16 mm for V 2, 50 mm for V 3 to 6 and 100 mm for larger bores. `-VKC` after a hardened
code orders the bore with an H7 tolerance: `FNCLBH-V10.5-D30-L30.5-VKC`.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a size that is not
listed, a length outside its range or not in 0.1 mm steps, a wall thinner than the machining limits, a D the type is not made in, or VKC outside its
conditions. A code written in the other page's way (`NCLCH6-12-25.5`) or without a hyphen is answered with the code it stands for.

## What is modeled

A sleeve along the X axis, the first end face at x = 0.

- **Printed and checked:** L, the bore V and the outer diameter D, each against its printed limits; the chamfer of both outer edges inside its printed
  range, each leg on its own; the bore edges are sharp, as drawn.
- **Drawn at the middle of the limits:** the bore, V + 0.2 mm, because the limits +0.1 to +0.3 leave out the nominal value. D and L are nominal.
- **Approximate:** the chamfer. The page prints C0.1 to 0.2 for D 16 and smaller and C0.5 or less above; the largest value is drawn.
- **With VKC:** the bore is drawn at V. The page prints H7 without numbers, so the upper limit is not checked.
- **Not checked:** material, surface treatment, hardness, surface roughness and weight.

## What the page leaves open

- The first list of wall limits on p.2325 names no material. It is applied to the O1 tool steel types too, next to their own list, so a long O1 collar
  with a wall under 3 mm is refused.
- Between L 50.0 and 50.5 no wall limit is printed; the stricter one is used.
- The tables with listed sizes offer thin long sleeves (V 8, D 10, L 100) and print no wall limit beside them; they are offered as printed.
- Hardened 1045 carbon steel may be under 45 HRC, depending on thickness and length; the page names no size for that.
- "Not available for FSASCH" on p.2325 does not say what is meant. It is read as D 61 to 100, which are refused for `FSASCH` anyway.
- `NCLC` and `ACSC` stand in the 304 stainless steel cell of p.2324; the material is stated that way.

## Other generators

Bearing spacers are made by `misumi.clbu.bearing-spacer` and `misumi.clbs.bearing-spacer`, washers by `misumi.fws.metal-washer`.
