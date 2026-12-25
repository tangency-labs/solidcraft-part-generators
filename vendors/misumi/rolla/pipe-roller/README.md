# MISUMI pipe rollers, straight type

`misumi.rolla.pipe-roller` 0.1.0: rollers made of a pipe with a press-fit bushing in each end, plain or with a urethane lining. Source: MISUMI FA catalog 2019 US, p.1157. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-L<L>`, for example `ROLLA30-8-L100`: pipe diameter 30, bushing bore 8, length 100 mm. The urethane types also need the lining thickness T: `ROLAU30-T3-8-L100`. `LC` in place
of `L` orders any whole mm: `ROLAU30-T3-8-LC253`.

| Type | Pipe | Outside | D |
| --- | --- | --- | --- |
| `ROLLA` | aluminum alloy | clear anodize | 20 to 80 |
| `ROLLM` | steel | electroless nickel plating | 20 to 50 |
| `ROLLS` | 304 stainless steel | none printed | 20 to 50 |
| `ROLAU`, `ROLAG` | aluminum alloy | urethane of Shore A90, A70; T 3, 5 or 10 | 20 to 80 |

**The lining lies outside D here:** `ROLAU30-T3` is 36 mm over the lining, unlike the other rollers of the catalog. L is 100, 150 or 200 mm for D 20 and 100 to 500 mm in 50 mm steps for the others;
LC is 50 to 499 mm and shorter than the longest L of its D.

A code that is not in the catalog is refused with the reason and the printed list, in the same words from SolidCraft and from the checker. An L that is not listed is answered with the LC
code, a missing T with the codes that have it.

## What is modeled

Three or four bodies along the X axis, one end face at x = 0: the pipe, a bushing in each end, and the lining.

- **Printed and checked:** D, L, the inside d1 of the pipe in its material, the seats D1 of depth B, both bushings D1 x d x B and their places, the lining from D to D + 2T.
- **Not checked:** the roundness of d1 (the page says that it is distorted to some extent), tolerances, roughness, hardness and material.
- **Left out:** the tapped holes in the small sketch beside the LC alteration; the drawing of the product has none and no thread is printed.

The page prints one full code, `ROLAU30 T3-8-LC253`. The form with a listed length, such as `L100`, follows the column heads of its availability tables.
