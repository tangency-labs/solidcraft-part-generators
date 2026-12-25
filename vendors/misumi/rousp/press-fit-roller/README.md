# MISUMI press-fit straight rollers

`misumi.rousp.press-fit-roller` 0.1.0: straight rollers whose core is pressed into a cover of urethane, foam urethane or rubber sponge. Source: MISUMI FA catalog 2019 US,
p.1155. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-<L>`, for example `ROUSP20-8-30`: outer diameter 20, bore 8, length 30 mm. `-MC` at the end adds two tapped holes, `-UDC` changes the cover to
antistatic urethane. One alteration per code.

| Type | Core | Cover | D | Alterations |
| --- | --- | --- | --- | --- |
| `ROUSP` | 304 stainless steel | urethane, Shore A90 | 20 to 50 | MC, UDC |
| `ROUAP` | aluminum alloy | urethane, Shore A90 | 20 to 50 | MC, UDC |
| `ROMAP` | aluminum alloy | foam urethane, Shore A65 | 20 to 50 | MC |
| `ROSAP` | aluminum alloy | chloroprene rubber sponge, Shore A25 | 25, 30, 50 | none |

There are 20 pairs of D and d and lengths of 15 to 50 mm. A code that is not in the catalog is refused with the reason and the printed list, in the same words from SolidCraft and
from the checker.

## What is modeled

A roller along the X axis, one end face at x = 0. The core and the cover are two bodies.

- **Printed and checked:** D, d and L; the cover of 3 mm; the relief d + 1 between the two bore lengths of 2 x d; with `-MC` the two threads, one up and one
  toward the viewer, and the clearance holes M + 1 through the cover.
- **Drawn with a choice:** every roller longer than 4 x d has the relief; the page says that there may be none in some cases. The `-MC` holes are at L/2: the page
  draws them there without a dimension.
- **Not checked:** the press fit, tap drills (not printed), tolerances, roughness, hardness and material.

`-MC` is refused for `ROSAP`, because the page draws the holes through a urethane cover only.

## Other generators

The rollers with a baked lining are made by `misumi.rols.roller` and, with tapped holes, `misumi.rolsn.tapped-roller`.
