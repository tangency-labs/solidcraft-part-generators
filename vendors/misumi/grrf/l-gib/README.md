# MISUMI configurable L-gibs

`misumi.grrf.l-gib` 0.1.0: L-shaped gibs with a length and hole positions of your choice (GRRF, GRRMF, GRMZF). Source: MISUMI FA catalog 2019 US,
p.730. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI. The gibs with fixed lengths are `misumi.grr.l-gib`.

## Codes

`<type><B>-<T>-<S>-<A>-E<mm>-F<mm>[-G<mm>[-H<mm>]]`, for example `GRRF20-20-5-175-E8.0-F95.0-G160.0`: B 20 wide, T 20 thick, relief S 5 deep,
A 175 long, holes at 8, 95 and 160 mm from the left end.

`GRRF` is steel, `GRRMF` steel, hardened and nickel plated, `GRMZF` bronze with solid lubricant.

| B | T | S | A with 2 holes | A with 3 holes | A with 4 holes |
| --- | --- | --- | --- | --- | --- |
| 15 | 10, 15 | 5 | 40 to 120 | | |
| 20 | 15, 20 | 5, 8, 10 | 60 to 99 | 100 to 200 | |
| 25 | 20, 25 | 8, 10, 15 | 80 to 129 | 130 to 179 | 180 to 250 |
| 30 | 25, 30 | 10, 15 | 100 to 149 | 150 to 199 | 200 to 250 |

A is ordered in 1 mm steps, hole positions in 0.5 mm steps inside the range the page prints for them. `GRMZF` has slightly shorter upper ends and
gaps in A (96 to 99, 126 to 129, 166 to 169, 196 to 199, 251 to 254), and goes up to A 300 with B 30.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. Counterbores that would run into
each other or out of the end are refused as well.

## What is modeled

An L-shaped bar as the front view shows it: A along X, B along Y, the counterbored face on top. The relief is at the lower edge, on the back.

- **Printed and checked:** A, B, T, W, S against its limits, E, F, G, H from the left end, Y from the upper edge, d1, d2, h.
- **Drawn at the middle of the limits:** S + 0.035 mm, because the limits +0.02 to +0.05 leave out the nominal value.
- **Largest printed value:** the corners, C0.5 or less, are drawn C0.5.
- **Left out:** the small radius between leg and ledge, and the lubricant plugs of `GRMZF`.
- **Not checked:** other tolerances, surface roughness, material, hardness and surface treatment.
