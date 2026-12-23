# MISUMI open end and long timing belts

`misumi.tbo.timing-belt` 0.1.0: the open end belts of p.1445 and the joint-machined long belts of p.1444 of MISUMI's 2019 US catalog.
Every data row in `data/` cites its source. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-<belt type><width code>-<teeth>`, for example `TBO-H100-1100` or `LTBJ-AT5150-800`. The overall length is teeth x pitch.

| Type | Material | Belt types | Sold as |
| --- | --- | --- | --- |
| `TBOG` / `TBO` | rubber / polyurethane | XL, L, H (rubber H has no width) | open end |
| `HTBOG` / `HTBO` | rubber / polyurethane | S3M (polyurethane only), S5M, S8M | open end |
| `PTBOG` | rubber | P5M, P8M | open end |
| `TTBO` | polyurethane | T5, T10, AT5, AT10 | open end |
| `LTBJ` | polyurethane | L, H, S5M, S8M, T5, T10, AT5, AT10 | long |
| `LTBN` | cloth on the back | L, H, T10 | long |
| `LTBR` | cloth on both sides | T5, T10 | long |

The teeth range depends on the belt type and on open end or long; a code outside it, an unlisted width, or a width whose tension cell
shows a dash for the material is refused with the reason. A code that lacks a hyphen is answered with the code it stands for.

## What is modeled

A straight solid strip along X of the overall length (teeth x pitch), the total thickness H along Y and the width along Z.

- **Printed and checked:** the length, H (the polyurethane S3M, S5M and S8M have their own H) and the width.
- **Not modeled:** teeth (h, L, Lr, l, radii and angles are printed), pitch line, core wire, cloth, joint, end faces and materials. A long
  belt is drawn straight, not as a loop.

The page has no legend for a dash in a tension cell. A rubber unit mass is printed for H, but no rubber H width has a tension, so
`TBOG-H...` is refused. The part number example LTBR-H200-300 disagrees with the Available Types table, which prints no dot for H
under LTBR; the table is followed.
