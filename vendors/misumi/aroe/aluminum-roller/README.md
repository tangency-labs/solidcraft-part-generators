# MISUMI aluminum rollers

`misumi.aroe.aluminum-roller` 0.1.0: aluminum roller tubes with a bearing seat at both ends (AROE). Source: MISUMI FA catalog 2019 US, p.1156. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

`AROE<D>-<L>-<d>-B<B>-P<P>`, for example `AROE30-100-24-B6-P22`: outside diameter 30, length 100, seats of diameter 24 and depth 6, bore 22 mm. All in whole mm.

| Letter | What it is | Range |
| --- | --- | --- |
| D | outside diameter | 30, 40, 50, 60 |
| L | length | 50 to 300 |
| d | seat at both ends, H7 | 19 to 55, at most D - 5 |
| B | depth of each seat | 4 to 15 |
| P | bore between the seats | 15 to 53, at most d - 2 |

A value outside its range is refused with the printed range or limit, in the same words from SolidCraft and from the checker. A code without the letters or the hyphens is answered
with the code it stands for.

## What is modeled

One body along the X axis, one end face at x = 0.

- **Printed and checked:** D, L, the seat d and its depth B at both ends, and the bore P between them.
- **Not checked:** the H7 tolerance, material and surface treatment. No other tolerance is printed. Edges and corners are sharp, as drawn.

The drawing labels the outside diameter with a small d; it is read as the D of the size table.
