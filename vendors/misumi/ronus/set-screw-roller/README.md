# MISUMI straight rollers with set screw holes

`misumi.ronus.set-screw-roller` 0.1.0: lined rollers whose core stands out of the lining at one end or at both, with two set screw holes in each bare end. 17 types. Source: MISUMI
FA catalog 2019 US, p.1154. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-<L>`, for example `RONSS20-8-30`; the types with a selectable lining thickness also need T: `ROEKUA50-15-80-T10`. `-UDC` at the end changes the lining to antistatic
urethane: `RONUS20-8-30-UDC`. L is the length of the lining; the core is longer by B for each bare end.

| Types | Holes | Lining | D | L |
| --- | --- | --- | --- | --- |
| `RONUS`, `RONUA`, `RONGS`, `RONGA`, `RONHA`, `RONSS`, `RONSA`, `RONTS` | both ends | 3 mm | 20 to 50 | printed list, 15 to 100 |
| `ROEKUS`, `ROEKUA`, `ROEKGS`, `ROEKGA`, `ROEKHA` | one end | T 5 or 10 mm | 40 to 100 | 10 mm steps, 30 to 100 |
| `ROENUS`, `ROENUA`, `ROENGA`, `ROENHA` | both ends | T 5 or 10 mm | 40 to 100 | 10 mm steps, 30 to 100 |

D 40 has T 5 and L 30 to 50 only. A code that is not in the catalog is refused with the reason and the printed list, in the same words from SolidCraft and from the checker; a missing T is
answered with the codes that have it.

## What is modeled

A roller along the X axis. The bare end with the set screw holes is at x = 0. The core and the lining are two bodies.

- **Printed and checked:** D, T, d, L, B, the total length, the place of the lining on the core, every thread with its size, its place B/2 from the end and its side (one up, one
  toward the viewer), and the relief d + 1 between the two bore lengths of 2 x d.
- **Drawn with a choice:** every core longer than 4 x d has the relief; the page says that there may be none in some cases.
- **Not checked:** tap drills (not printed), tolerances, roughness, hardness and material. Set screws are not drawn.

## Other generators

The rollers whose tapped holes go through the lining at mid-length are made by `misumi.rolsn.tapped-roller`.
