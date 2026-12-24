# MISUMI press-fit rollers with bearings

`misumi.rorusp.bearing-roller` 0.1.0: straight rollers with a ball bearing in each end, whose core is pressed into a cover of urethane, foam urethane or rubber sponge. Source: MISUMI FA
catalog 2019 US, p.1156. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `RORUSP25-30`: outer diameter 25, length 30 mm. The bearing follows from D. `-UDC` at the end changes the cover to antistatic urethane, `-SB` the bearings to
stainless steel. One alteration per code.

| Type | Core | Cover | Alterations |
| --- | --- | --- | --- |
| `RORUSP` | 304 stainless steel | urethane, Shore A90 | UDC, SB |
| `RORUAP` | aluminum alloy | urethane, Shore A90 | UDC, SB |
| `RORMSP` | 304 stainless steel | foam urethane, Shore A65 | SB |
| `RORMAP` | aluminum alloy | foam urethane, Shore A65 | SB |
| `RORSSP` | 304 stainless steel | chloroprene rubber sponge, Shore A25 | none |
| `RORSAP` | aluminum alloy | chloroprene rubber sponge, Shore A25 | none |

| D | Bearing bore d | L |
| --- | --- | --- |
| 25, 30 | 6, 8 | 20, 25, 30, 40, 50 |
| 35, 40, 50 | 10, 12, 15 | 25, 30, 40, 50 |

A code that is not in the catalog is refused with the reason and the printed list, in the same words from SolidCraft and from the checker.

## What is modeled

Four bodies along the X axis, one end face at x = 0: the core, a bearing in each end and the cover.

- **Printed and checked:** D and L; the cover of 3 mm; the hole dh; the seats D1 of depth B; both bearings d x D1 x B and their places.
- **Simplified:** a bearing is one plain ring.
- **Not checked:** the press fit, tolerances, roughness, hardness and material.

## Other generators

The press-fit rollers without bearings are made by `misumi.rousp.press-fit-roller`.
