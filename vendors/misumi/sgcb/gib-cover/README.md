# MISUMI gib covers

`misumi.sgcb.gib-cover` 0.1.0: the flat steel plates that close a gib slide from above (SGCB). Source: MISUMI FA catalog 2019 US, p.737. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`SGCB<B>-<A>-<T>`, for example `SGCB40-50-5`: B 40 wide, A 50 long, T 5 mm thick. `-ZC` at the end changes the four through holes to counterbored
holes: `SGCB50-60-9-ZC`.

| B | A | T |
| --- | --- | --- |
| 40 | 40, 50 | 5, 9, 12 |
| 50 | 50, 60 | 5, 9, 12 |
| 60 | 60, 80, 100 | 5, 9, 12 |
| 80 | 80, 100, 120 | 5, 9, 12 |

ZC is offered for T 9 and 12. `codes.txt` lists all 50 parts. A code that the page does not offer is refused with the reason, in the same words from
SolidCraft and the checker; a code that lacks one hyphen is answered with the code it stands for.

## What is modeled

A plate as the front view shows it: A along X, B along Y, the face you look at on top.

- **Printed and checked:** A, B, T, the place of the holes (X from both ends, Y between the rows), the hole diameter N, and with ZC the counterbore d1,
  its depth h and the through hole d2. The counterbores are open to the front face.
- **Largest printed value:** the four corners, C0.5 or less, are drawn C0.5.
- **Drawn without a number:** the hole rows are centered in B.
- **Not checked:** tolerances, surface roughness, material, hardness and surface treatment.

The gibs that go under these covers are `misumi.sgra.gib`.
