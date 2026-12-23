# MISUMI stainless round wire springs UL and UTT

`misumi.ul.round-wire-spring` 0.1.0: stainless compression springs chosen by outside diameter and free length. Source: MISUMI FA catalog
2019 US, p.2540 (drawings, UL) and p.2541 (UTT). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `UL16-80` or `UTT6-35`: outside diameter 16 and free length 80 mm. Only the sizes the two tables print are
offered: 115 UL sizes (D 2 to 20) and 85 UTT sizes (D 3 to 20). Any other size is refused with the printed list, and the other type is named
when it has the size. The alteration LKC is refused as not modeled.

## What is modeled

An open helix of round wire on the Z axis, from z = 0 to z = L.

- **Printed and checked:** the outside diameter D, the wire diameter d and the free length L.
- **Derived:** the number of turns: solid length / d for the sizes with ground ends, solid length / d - 1 for those with an asterisk (ends
  not ground). The page prints no turns; it calls the solid length a reference value.
- **Approximate:** the hand (right-hand, as the figures look; the page prints none).
- **Left out:** the closed ends, and the ground ends of the sizes without an asterisk. The page draws them, but prints no dimension for them, so the
  two ends of the generated spring are open wire, not closed flat seats.

`codes.txt` builds the first, the middle and the last length of every diameter of both types.
