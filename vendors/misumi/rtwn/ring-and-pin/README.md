# MISUMI internal retaining rings, hair pins and cotter pins

Version 0.1.0: from MISUMI's 2019 US catalog p.2460. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or
images are included.

## Codes

| Type | Sizes (No.) | Codes | Example |
| --- | --- | --- | --- |
| `RTWN` internal retaining ring, spring steel | 10 to 80, 31 sizes | 31 | `RTWN20` |
| `RTWS` internal retaining ring, stainless steel | as RTWN | 31 | `RTWS35` |
| `RNPN` hair pin | 6, 8, 10, 12 | 4 | `RNPN6` |
| `JNPN`, `JNSPN` (stainless) hair pin | 4, 5, 6, 8, 10, 12 | 12 | `JNSPN8` |
| `NPN`, `NSPN` (stainless) cotter pin | 0.8 to 5, with the lengths the table prints | 40 | `NSPN3.2-20` |

Anything else is refused with the reason and, where there is one, the near code. `codes.txt` builds every code.

## What is modeled

- Rings: free state, axis Z, lower face at z = 0, opening at -Y. Printed d3, t, b, a and d0.
- Cotter pins: along +X, eye at -X, legs closing at x = 0; the short leg (L) at +Y, the long leg (L + a) at -Y.
- Hair pins: round wire along its center line in the XY plane, straight leg along X, loop at -X, bump and tail at +Y. The path
  points of each size are configuration values of the recipe, worked out from the printed sizes, `data/scaled.csv` and bend
  radii of one wire diameter.

## Scaled and appearance

`data/scaled.csv` lists the values scaled from the drawings; `data/appearance.csv` the outlines the page does not size. Neither is
dimension-checked. The first valley of JNPN and JNSPN is drawn 32 px above the straight leg where h is 416 px, so it nearly touches it;
JN4 is held at 0.1 mm so that the wire does not touch itself.

## Left out

The threaded inserts HLTS and HLSS (p.2461): the page prints the length after insertion, pitch and tap pilot hole, but no outer
diameter or wire section of the insert. The taps and tools on that page.
