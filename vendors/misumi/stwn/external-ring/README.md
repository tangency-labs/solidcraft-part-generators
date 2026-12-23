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

- C-rings: free state, axis Z, lower face at z = 0, opening at -Y. Printed d3, t, b, a and d0. No. 8 and less have one slot across
  both ears, No. 10 and up a round hole in each ear, as the page draws them. STWN and STWS differ in d3, t, b, a and d0 up to No. 8.
- E-rings: opening at -Y, printed d, D, H and t.

## Scaled and appearance

The gap between the jaws of a C-ring (`data/scaled.csv`) is scaled from the drawing. The outer outline, the ears, the position of the
holes and the slot, and the pockets, lands and jaw faces of the E-ring are not printed. None of these is dimension-checked.

The printed a of STWN No. 23 (4.5) is larger than that of No. 24 (4.2); it is used as printed.
