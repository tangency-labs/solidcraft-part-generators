# MISUMI disk springs

`misumi.srbn.disk-spring` 0.1.0: conical disk springs in their free shape, D 8 to 50 mm. Source: MISUMI FA catalog 2019 US, p.2523. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-A` (light) or `<type><D>-B` (heavy): `SRBN22.5-A`. SRBN is 1065 or 1070 carbon steel with black oxide (D 45 and 50 are not treated),
SSRBN 304 stainless steel; both have the same sizes. A code that is not offered is
refused with the reason, in the same words from SolidCraft and from the checker.

D: 8, 10, 12.5, 14, 16, 18, 20, 22.5, 25, 28, 31.5, 35.5, 40, 45, 50.

## What is modeled

One spring on the X axis, lying on its wide side at x = 0. Its section is a tilted rectangle, as the page draws it.

- **Printed and checked:** D at the upper corner of the outer edge, d at the lower corner of the inner edge, H and t, all nominal.
- **Follows from them:** the tilt of the section (`data/tilt.csv`). The page gives h as H less t, which leaves out the tilt of the edge, so h measured on
  the model is up to 0.014 mm larger than printed.
- **Not modeled:** the spring under load, and stacks. The catalog's reference loads at 75% deflection are in `data/sizes.csv` and are not checked.
