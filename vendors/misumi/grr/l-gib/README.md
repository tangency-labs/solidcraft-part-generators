# MISUMI L-gibs

`misumi.grr.l-gib` 0.1.0: L-shaped gibs that hold and guide a slide (GRR, GRRN, GRRM, GRRMN, GRMZ, GRRP). Source: MISUMI FA catalog 2019 US, p.729.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><B>-<A>-<S>`, for example `GRR20-100-10`: B 20 wide, A 100 long, relief S 10 deep.

| Type | |
| --- | --- |
| `GRR` | steel |
| `GRRN` | steel, two dowel holes |
| `GRRM` | steel, hardened and nickel plated |
| `GRRMN` | the same with two dowel holes |
| `GRMZ` | bronze with solid lubricant, not in B 12.5 |
| `GRRP` | polyethylene, not in B 12.5, nor 15-150, 25-250, 30-300 |

| B | T | S | A |
| --- | --- | --- | --- |
| 12.5 | 10 | 5 | 30, 40, 60, 80, 100, 120 |
| 15 | 10 | 5 | 40, 60, 80, 100, 120, 150 |
| 20 | 15 | 8, 10 | 60, 80, 100, 120, 150, 200 |
| 25 | 20 | 10, 12, 15 | 80, 100, 120, 150, 200, 250 |
| 30 | 25 | 12, 15, 20 | 80, 100, 120, 150, 200, 300 |

`-SC<depth>` makes the relief another whole number of millimeters deep, 1 to T - 2, as in `GRR20-100-8-SC5`.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. `GRRMG`, with an oil groove, is
refused too: the page does not say where the groove starts and ends for every length. The answer names the same part without the groove.

## What is modeled

An L-shaped bar as the front view shows it: A along X, B along Y, the counterbored face on top. The relief is at the lower edge, on the back.

- **Printed and checked:** A, B, T, W, S against its limits, SC, X at both ends, Y from the upper edge, d1, d2, h, the number of holes, d3 and l.
- **Drawn at the middle of the limits:** S + 0.035 mm, because the limits +0.02 to +0.05 leave out the nominal value. `GRRP` and SC are nominal.
- **Drawn without a number:** the pair of dowel holes is centered on A.
- **Largest printed value:** the corners, C0.5 or less, are drawn C0.5.
- **Left out:** the radius of 0.2 mm or less between leg and ledge, and the lubricant plugs of `GRMZ`.
- **Not checked:** other tolerances, surface roughness, material, hardness and surface treatment.
