# MISUMI urethane washers

`misumi.urws.urethane-washer` 0.1.0: flat urethane washers and discs in 29 materials and grades. Source: MISUMI FA catalog 2019 US, pp.2570 and 2571. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

- Selectable, `<type><D>-<V>-<T>`: `URWL20-10-5`. Types URWS, URWH, URWM, URWL, UAWS, UAWH, UAWM, URHWH, UREWH, UREWM.
- Configurable, `<type>-D<D>-V<V>-T<T>`: `URFM-D19-V3-T4.5`. V0 is a disc without a hole; `T8` is read as `T8.0`. Types
  URFS, URFH, URFM, URFL, URFY, URFHE, URFME, URFLE, UAFSN, UAFH, UAFM, URHFH, VULFH, VULFM, UREFH, UREFM, URCES, URCEH, URCEM.

The material, hardness and color of each type are in `data/types.csv`. Configurable sizes: D 6 to 100 (VULFH and VULFM to 45) in 1 mm steps; V 2 to 41
for D up to 45, 10 to 70 up to 80, 20 to 80 above, and at most D - 4; T 1.0 to 10.0 in 0.5 mm steps (VULFH, VULFM from 3.0; URCES, URCEH, URCEM from
5.0). A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body on the X axis, a flat face at x = 0.

- **Printed and checked:** D, V and T, all nominal, for the standard grade and the precision grade alike.
- **Not offered here:** URWHS and URWMS, the adhesive washers of p.2571.
- **Contradiction on the page:** p.2571 prints UREWH as Shore A70 and UREWM as A90 in the type table, and the other way around beside the size table. Both
  values are given with these parts; ask MISUMI which one is right. The shape is not affected.
