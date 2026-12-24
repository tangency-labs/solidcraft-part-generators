# MISUMI pipe rollers, bearing type

`misumi.rorla.bearing-pipe-roller` 0.1.0: rollers made of a pipe with a ball bearing in each end, plain or with a urethane lining. Source: MISUMI FA catalog 2019 US, pp.1158-1159.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-L<L>`, for example `RORLA50-20-L300`: pipe diameter 50, bearing bore 20, length 300 mm. The urethane types also need the lining thickness T: `RORLAU30-T3-8-L100`. `LC` in
place of `L` orders any whole mm: `RORLA50-20-LC151`. D 30 has two bearings of bore 8: `8` (19 x 6) and `8A` (22 x 7).

| Type | Pipe | Outside | D |
| --- | --- | --- | --- |
| `RORLA` | aluminum alloy | clear anodize | 20, 30, 40, 50, 60, 80 |
| `RORLM` | steel | electroless nickel plating | 20, 30, 35, 40, 50 |
| `RORLS` | 304 stainless steel | none printed | 20, 30, 35, 40, 50 |
| `RORLAK`, `RORLAU`, `RORLAG` | aluminum alloy | urethane of Shore A95, A90, A70; T 3, 5 or 10 | 20, 30, 40, 50, 60, 80 |
| `RORLSU`, `RORLSG`, `RORLSH` | 304 stainless steel | urethane of Shore A90, A70, A50; T 3, 5 or 10 | 20, 30, 40, 50 |

**The lining lies outside D here:** `RORLAU30-T3` is 36 mm over the lining, unlike the other rollers of the catalog. L is 100, 150 or 200 mm for D 20 and 100 to 500 mm in 50 mm steps for the others;
LC is 50 to 490 mm and shorter than the longest L of its D.

A code that is not in the catalog is refused with the reason and the printed list, in the same words from SolidCraft and from the checker. `RORLAH` and `RORLA` with D 35 are refused
because the tables of the two pages disagree on them.

## What is modeled

Three or four bodies along the X axis, one end face at x = 0: the pipe, a bearing in each end, and the lining.

- **Printed and checked:** D, L, the inside d1 of the pipe in its material, the seats D1 of depth B, both bearings d x D1 x B and their places, the lining from D to D + 2T.
- **Simplified:** a bearing is one plain ring.
- **Not checked:** the roundness of d1 (the page says that it is distorted to some extent), tolerances, roughness, hardness and material.
- **Left out:** the relief on the end faces beside the inner ring; the page mentions it and prints no size.

## Other generators

The pipe rollers with press-fit bushings are made by `misumi.rolla.pipe-roller`.
