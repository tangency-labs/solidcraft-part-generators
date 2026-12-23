# MISUMI miniature linear guides with long blocks

`misumi.sselb.miniature-guide` 0.1.0: a stainless steel rail with 1 to 4 long blocks, heights 6, 8, 10, 13, 16 and 20 mm. Source: MISUMI FA
catalog 2019 US, pp.620 and 621 (types, dimensions, alterations) and pp.608 and 609 (rails cut to length, greases). Every data row in `data/`
cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type>[-MX]<H>[L|G]-<L>[-<alteration>]`, for example `SSELB10-275`: one block, height 10, rail 275 mm long.

| Types | Blocks | Rail length L |
| --- | --- | --- |
| `SSELB`, `SSELBV`, `SSELBZ` | 1 | selectable: 2 G + a whole number of hole pitches F |
| `SSEL2B`, `SSEL2BV`, `SSEL2BZ` | 2 | the same |
| `SSELBL`, `SSELBLV`, `SSELBLZ` | 1 | cut to length in 1 mm steps |
| `SSEL2BL`, `SSEL2BLV`, `SSEL2BLZ` | 2 | the same |

No letter is the high grade, `V` the precision grade, `Z` the standard grade with slight clearance. H 6 is sold in high grade only.

| H | L, 1 block | from, 2 blocks | from, 3 blocks (`B3`) | from, 4 blocks (`B4`) | F | G |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | 40 to 100 | 70 | 85 | - | 15 | 5 |
| 8 | 40 to 130 | 85 | 115 | - | 15 | 5 |
| 10 | 55 to 275 | 95 | 155 | 195 | 20 | 7.5 |
| 13 | 70 to 470 | 120 | 170 | 220 | 25 | 10 |
| 16 | 110 to 670 | 150 | 230 | 270 | 40 | 15 |
| 20 | 160 to 700 | 220 | 280 | 340 | 60 | 20 |

- `-MX` before H: lubrication unit, H 10 to 20. The catalog prints the same dimensions with it; the unit is not drawn.
- `L` or `G` after H: another grease. Not with `-MX`.
- `-MC`: tapped rail holes instead of counterbored ones. `-LLC`, `-RLC`: the left or right rail end cut, H 10, 13 and 16, selectable lengths
  only. `-B3`, `-B4`: 3 or 4 blocks on a 1-block type. One alteration per code: the page prints no combination.

A rail cut to length takes its number of holes M from the table on p.608, and both ends have G = (L - (M - 1) x F) / 2.

## Sides

The rail lies along X from x = 0, its underside at z = 0. The **reference side is +Y** on block and rail, the product ID side is -Y. Seen from the
product ID side, the left end (`LLC`) is x = 0. The groove that marks the reference side is drawn without dimensions, so it is not modeled.

## What is modeled

- Rail: W1 x H1 with the bottom chamfers Ca, and the counterbored (d1, d2, h) or tapped holes.
- Block: the metal body (L2 long) with the top chamfers Cb and the mounting threads, and one end cap at each end up to L1. H 6 has two threads in
  the middle of the block, the other sizes four.
- Threads are plain holes of the nominal diameter, as deep as the printed thread.

Not modeled: ball grooves, balls, seals, cap screws, the drill below the block threads, the lubrication unit. `generator.toml` lists everything
that is appearance only (`not_guaranteed`).

## Refused

Each refusal names the reason, and the right code where there is one: heights and lengths the page does not print; `WC` (two matched rails); the
plated `RSELB` types; and the carbon steel `SELB` types, which the newest file of p.620 (January 2020) no longer prints. For `SELB10-275` the answer
is `SSELB10-275`, which has the same dimensions.
