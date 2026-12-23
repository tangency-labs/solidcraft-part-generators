# MISUMI rack gears

`misumi.rgea.rack-gear` 0.1.0: straight-toothed racks with 20 degree pressure angle, module 0.5 to 3.0. Source: MISUMI FA catalog 2019 US,
p.1505 (standard lengths) and p.1506 (configurable lengths). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Form | Types | Example |
| --- | --- | --- |
| `<type><module>-<nominal>-<N, A, ST, Z>` | RGEA, RGEAS, RGEAB, RGEAM, and the economy RGEAR, RGEAMR (N only) | `RGEA1.0-500-A` |
| `<type><module><N, HT, ST, Z>-<L>[-A<a>[-B<b>[-C<c>]]]` | RGEAL, RGEABL, RGEASL, RGEAML | `RGEAL2.0Z-300-A50-B100-C100` |
| `<type><module><N, HT, ST, Z>-<L>[-K<k>-B<b>]` | LRGEA, LRGEAS | `LRGEA2.0ST-900-K5-B200` |

`-MC<M>` taps the machined end and `-WMC<M>` both ends (module 1.0 to 3.0). `N` has no mounting holes, `A` and `HT` are tapped from the
bottom, `ST` tapped from the side, `Z` counterbored from the side. The module is written with one decimal.

A code the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker.

## The model

The rack lies along X with the machined end at x = 0, the front face (side holes) at y = 0 and the teeth toward +Z. The first tooth crest is
P/2 from the machined end. One tooth gap is cut and patterned. Up to three tapped mounting holes each have a thread feature; with more
(the number-of-holes types, and six holes on the 1000 mm RGEAS) they are plain tap drill holes and the thread is named in the description.

- **Printed and checked:** L, W, H, the pitch line h, pitch and pressure angle, every mounting and end hole with its position and depth.
- **Approximate, never checked:** the tooth depth (standard tooth form, not printed: 1.25 x module for the printed 20 degrees and module;
  1.24 x module for RGEAS1.0-Z, so that the 6.5 counterbore does not touch the root) and the sharp root; tap drills; the position across the width of bottom
  and end holes.
- **Not guaranteed:** where the printed L is not a whole number of pitches (RGEA and RGEAR nominal 100, and nominal 300 in modules 2.0
  to 3.0) the far end does not end at P/2 and the printed number of effective teeth is not reproduced (38 teeth printed for RGEA2.5-300
  do not fit into its 296 mm as drawn). The drawing shows P/2 at both ends and does not say which end differs: keeping it at x = 0 is our
  choice. The economy types and the far end of
  the configurable types have no printed tooth position.

## Left out

Number-of-holes lengths above 980 mm: the table ends there, while the drawing heading says 980 or 1980 and the example uses 1800.

Our own limit, not the catalog's: hole positions that would open an end face or run into the next hole, and two end taps that would meet.
