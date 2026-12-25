# MISUMI work guides

`misumi.wgh.work-guide` 0.1.0: blocks with a 30 degree lead-in slope that guide a workpiece into its place. Source: MISUMI FA catalog
2019 US, pp.1724 and 1725 (one spread). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-<A>-<H>-<T>`, for example `WGHJ-40-10-20`, `WGLM-40-20-20`, `WGDLJ-20-10-3` or `WGDM-30-10-10`. H (and T of the last two shapes)
go in 1 mm steps.

| Types | Shape | A | H | T |
| --- | --- | --- | --- | --- |
| `WGHBC`, `WGHMC`, `WGHSC`, `WGHJC`, `WGHNC` | straight, compact | 17, 20 (T 10); 20, 30 (T 12) | 6 to 10 | 10, 12 |
| `WGHB`, `WGHM`, `WGHHB`, `WGHHM`, `WGHA`, `WGHS`, `WGHJ`, `WGHN`, `WGHNE`, `WGHPT` | straight | 20 to 50 (T 12, 15); 30 to 60 (T 20, 25); 40 to 60 (T 30) | 10 to 30; 15 to 30 (T 25, 30) | 12, 15, 20, 25, 30 |
| the same with `WGL` for `WGH` | L-shaped | as above | as above | as above |
| `WGDLJ`, `WGDLN`, `WGDLNE` | corner with a shelf at height H | 15, 20, 30, 40, 50 | 3 to 5 ... 42 | 2 to 5, 3 to 10, 3 to 15 |
| `WGDB`, `WGDM`, `WGDHB`, `WGDHM`, `WGDS`, `WGDJ`, `WGDN`, `WGDNE` | block with a foot of height H | 20, 30, 40, 50, 60 | 3 to 12, 5 to 20, 10 to 25 | 2 to 15 |

A code the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker, and with the compact or
standard type of the same material when that one has the size. A code that lacks one hyphen is answered with the code it stands for. The
page's own example `WGLMC-15-8-10` is refused: no table row lists an A of 15 for it.

**Not made:** the angle type `WGN`. The page dimensions the foot of the angle but not the thickness of its upright, and the two views draw
that thickness differently.

## What is modeled

The guide stands on its mounting face z = 0 and the counterbores open in the top face. Straight and pedestal types have their back face at
x = 0, guide toward +X and are centered on y = 0. The two corner types have their outer faces at x = 0 and y = 0.

- **Printed and checked:** A, H, T, the start of the slope (h, b or B-5) and its 30 degrees, B, W, F, X, Y, and the holes d2 with their
  counterbores d1 by l.
- **Left out:** the round relief in the inner corner of the L-shaped and height adjusting types. It is drawn without a size, so the guiding
  faces meet in a sharp corner here; the real part has clearance there.
- **Sharp:** inside corners the page only limits (R2 or less, R0.5 or less).
- **Height adjusting type at its largest T:** for A 15, 20 and 30 the shelf then reaches the free ends of the walls, so the open corner below it
  disappears.
