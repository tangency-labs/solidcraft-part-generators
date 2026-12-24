# MISUMI miniature linear guides with standard, short and wide blocks

`misumi.sseb.miniature-guide` 0.1.1: a stainless steel rail with 1 to 4 blocks. Source: MISUMI FA catalog 2019 US, pp.614 and 615 (standard
blocks), 610 and 611 (short), 618 and 619 (wide), and pp.608 and 609 (rails cut to length, greases, plated types). Every data row in `data/`
cites its page. Not made, endorsed or checked by MISUMI. The guides with long blocks are `misumi.sselb.miniature-guide`.

## Codes

`<type>[-MX]<H>[L|G]-<L>[-<alteration>]`, for example `SSEB10-275`: one standard block, height 10, rail 275 mm long.

| Block | 1 block | 2 blocks | 1 block, rail cut to length | 2 blocks, rail cut to length | H |
| --- | --- | --- | --- | --- | --- |
| standard | `SSEB` | `SSE2B` | `SSEBL` | `SSE2BL` | 6, 8, 10, 13, 16, 20 |
| short | `SSEBS` | `SSE2BS` | `SSEBSL` | `SSE2BSL` | 8, 10, 13, 16 |
| wide | `SSEBM` | `SSE2BM` | `SSEBML` | `SSE2BML` | 8, 10, 13, 16, 20 |

No letter at the end is the high grade, `Z` the standard grade with slight clearance, and `V` the precision grade (standard blocks only).
H 6 is sold in high grade only.

Shortest rail in mm for 1, 2, 3 (`B3`) and 4 blocks (`B4`), and the longest one:

| H | standard | short | wide | longest | F | G |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | 25, 70, 85, - | - | - | 100 | 15 | 5 |
| 8 | 40, 70, 85, 115 | 40, 55, 85, 100 | 40, 70, 85, 115 | 130 | 15 | 5 |
| 10 | 35, 75, 115, 155 | 35, 75, 95, 135 | 35, 95, 115, 155 | 275 | 20 | 7.5 |
| 13 | 45, 95, 145, 170 | 45, 95, 120, 145 | 45, 120, 145, 170 | 470 | 25 | 10 |
| 16 | 70, 110, 190, 230 | 70, 110, 150, 190 | 70, 150, 190, 230 | 670 | 40 | 15 |
| 20 | 100, 160, 220, 280 | - | 100, 160, 220, 280 | 700 | 60 | 20 |

- A selectable length is 2 G + a whole number of hole pitches F. `SSEB` and `SSE2B` (high grade) go up to 265 mm on H 8, 355 mm on H 10 and
  720 mm on H 13.
- The types cut to length come in 1 mm steps. The number of holes M is in the table on p.608 (from 41 mm on H 6 and 8), and both ends have
  G = (L - (M - 1) x F) / 2.
- `-MX` before H: lubrication unit, standard and short blocks of H 10 and larger. The pages print one dimension table with and without it. **The
  unit is not drawn**: it sits at the block ends and may need room beyond the printed block length; the page prints no length for it.
- `L` or `G` after H: another grease. Not with `-MX`.
- `-MC`: tapped rail holes instead of counterbored ones. `-LLC`, `-RLC`: the left or right rail end cut, H 10, 13 and 16, selectable lengths
  only, not on 35 mm of H 10 and 45 mm of H 13. `-B3`, `-B4`: 3 or 4 blocks on a 1-block type. One alteration per code: the pages print no
  combination.

## Sides

The rail lies along X from x = 0, its underside at z = 0. The **reference side is +Y** on block and rail, the product ID side is -Y. Seen from the
product ID side, the left end (`LLC`) is x = 0. The groove that marks the reference side is drawn without dimensions, so it is not modeled.

## What is modeled

- Rail: W1 x H1 with the bottom chamfers Ca, and the counterbored (d1, d2, h) or tapped holes.
- Block: the metal body (L2 long) with the top chamfers Cb and the mounting threads, and one end cap at each end up to L1. The standard blocks
  have four blind threads (H 6: two, in the middle), the short blocks two, in the middle, and the wide blocks four that go through.
- Threads are plain holes of the nominal diameter; the blind ones are as deep as the printed thread.
- End cap width and height are **scaled from the drawing**, not printed dimensions, and never checked.

Not modeled: ball grooves, balls, seals, cap screws, the recesses in the block top, the drill below the block threads. `generator.toml` lists
everything that is not guaranteed (`not_guaranteed`).

## Refused

Each refusal names the reason, and the right code where there is one:

- heights and lengths the page does not print for that block, and alterations it does not offer;
- `-MX` on H 6 and 8 and on the wide blocks, and a grease letter with `-MX`;
- `WC` (two matched rails) and the plated `RSEB` types;
- the carbon steel `SEB`, `SEBS` and `SEBM` types, which the newest files of the pages no longer print. For `SEB10-275` the answer is `SSEB10-275`,
  which has the same dimensions;
- `SE2BL`: the type table of p.614 prints it once where the dimension table of the same page prints `SSEBV`;
- `SSEBS10-120-B3`, an example on p.611: 120 mm does not fit the printed G and F. The type cut to length, `SSEBSL10-120-B3`, is offered.
