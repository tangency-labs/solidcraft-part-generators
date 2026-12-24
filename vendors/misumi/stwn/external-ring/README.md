# MISUMI external retaining rings and E-rings

Version 0.1.0: from MISUMI's 2019 US catalog p.2459. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or
images are included.

## Codes

| Type | Sizes (No.) | Codes | Example |
| --- | --- | --- | --- |
| `STWN` external retaining ring, spring steel | 3 to 8 and 10 to 80 | 34 | `STWN20` |
| `STWS` external retaining ring, stainless steel | 4 to 8 and 10 to 80 | 33 | `STWS6` |
| `NETW` E-ring, spring steel | 1.2 to 9, 11 sizes | 11 | `NETW9` |
| `NETWS` E-ring, stainless steel | as NETW | 11 | `NETWS2.5` |

Anything else is refused with the reason and, where there is one, the near code. `codes.txt` builds every code.

## What is modeled

- C-rings: free state, axis Z, lower face at z = 0, opening at -Y. Printed d3, t, b, a and d0. No. 8 or less has one slot across
  both ears, No. 10 and up a round hole in each ear, as the page draws them. STWN and STWS have different d3, t, b, a and d0 up to
  No. 8 and share one table from No. 10.
- E-rings: opening at -Y, printed d, D, H and t.

d1, d2, m and n are the shaft and its groove and d4 is the clearance circle: they are in `data/` and are not part of the ring.

## Scaled and appearance

`data/scaled.csv` holds the widths scaled from the drawings: opening, hole spacing and ear width from No. 10; ear width and slot
length up to No. 8; the relief pockets of the E-ring. `data/appearance.csv` holds the outlines the page does not size. The jaws of
No. 8 or less are drawn as one line, so a 0.1 mm slit stands for the opening. None of these is dimension-checked.

The printed a of No. 23 (4.5) is larger than that of No. 24 (4.2); it is used as printed.
