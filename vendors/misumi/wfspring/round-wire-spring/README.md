# MISUMI round wire springs WF, WL, WT and WM

`misumi.wfspring.round-wire-spring` 0.1.0: spring steel compression springs chosen by outside diameter and free length. Source: MISUMI FA
catalog 2019 US, pp.2530 (WL), 2531 (WF), 2532 (WM) and 2533 (WT). Every data row in `data/` cites its page. Not made, endorsed or checked
by MISUMI. The stainless springs UL and UTT are made by `misumi.ul.round-wire-spring`.

## Codes

`<type><D>-<L>`, for example `WF13-60`: outside diameter 13 and free length 60 mm. Only the sizes the four tables print are offered.

| Type | Spring constant, N/mm | D | L | Sizes |
| --- | --- | --- | --- | --- |
| `WF` | 0.5 to D 16, 1.0 from D 18 | 3 to 27 | 5 to 90 | 182 |
| `WL` | 0.5 for D 2, 1.0 to D 16, 2.9 from D 18 | 2 to 27 | 5 to 100 | 194 |
| `WT` | 1.5 to D 4, 2.0 to D 16, 3.9 from D 18 | 3 to 27, not 12, 14 and 20 | 5 to 80 | 130 |
| `WM` | 2.0 to D 4, 2.9 to D 16, 4.9 from D 18 | 3 to 27 | 5 to 100 | 182 |

The asterisk and the parentheses that the tables print at some lengths are notes, not part of the code: write `WL2-5` and `WM3-25`. Any other
size is refused with the printed list and with the types that have it. The pages print no alteration, so a code with one is refused.

## What is modeled

An open helix of round wire on the Z axis, from z = 0 to z = L.

- **Printed and checked:** the outside diameter D, the wire diameter d and the free length L, at their nominal values. The tolerance of D is
  minus only, so a real spring is never larger than D.
- **Appearance, never checked:** the turns (solid length / d, less 1 for a length with an asterisk), the pitch and the right hand. The pages
  print none of them.
- **Left out:** the closed ends, which the figures show without a dimension, and any grinding. The pages say that WT and WM springs with an
  asterisk are not ground; for WF and WL they do not explain the asterisk.

## Oddities of the pages

- The D cell of one WL block (14 lengths, 5 to 70) is blank. It stands between D 4 and D 6 and is read as D 5, which the spring constant table lists.
- `WF5-40` and `WM5-50` are drawn with d as printed, but d, the solid length and the spring constant of these two rows do not fit together as
  in the other rows. Compare them with the maker's current data before you rely on the wire diameter.

`codes.txt` builds the first and the last length of every diameter of the four types, a middle one of WT and WM, and `WF4-65`, `WF5-40` and `WM5-50`.
