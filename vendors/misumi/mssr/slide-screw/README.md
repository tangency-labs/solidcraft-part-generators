# MISUMI miniature slide screws with resin nut

`misumi.mssr.slide-screw` 0.1.0: small stainless screws with a flanged resin nut, D 4 to 12 mm with leads 1 to 36 mm, and the nut bracket.
Source: MISUMI FA catalog 2019 US, p.850 (one end and both ends stepped) and p.851 (straight, nut alone, bracket). Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Part | Example |
| --- | --- | --- |
| `MSSRA<D><lead>-<L>-S<S>-Q<Q>` | screw with one stepped end, and nut | `MSSRA812-300-S10-Q5` |
| `MSSRW<D><lead>-<L>-F<F>-V<V>-S<S>-Q<Q>` | screw with both ends stepped, and nut | `MSSRW1202-250-F20-V6-S8-Q6` |
| `MSSR<D><lead>-<L>` | straight screw, and nut | `MSSR812-300` |
| `MSSRN<D><lead>` | nut alone | `MSSRN812` |
| `MSSRH<No.>` | nut bracket, No. 6, 8, 10 or 12 | `MSSRH8` |

`<D><lead>` is one of 401, 402, 601, 602, 609, 618, 801, 802, 812, 824, 1002, 1015, 1030, 1202, 1218, 1236. L, F and S are whole mm.
L is in the range printed for the size; F is 2 to 3, 4 or 5 times V and S the same with Q, as the table says for the size; V and Q are
the printed diameters. One limit is stricter than the table: with leads 12 and 24 and V or Q 4, F or S goes up to 11 mm (the page's
footnote). F and S must leave some thread between them, as L includes both; where that is shorter than the nut length A, the drawn nut
reaches over the journals.

## What is modeled

Screws lie along the X axis from x = 0. The nut's flange is on its +X end; S and Q are at that end of the screw, F and V at the other.

- **Printed and checked:** L, F, S, D, V, Q, the R0.3 journal roots; the nut's D1, H, A, T, B, its four holes d on P and the R0.2;
  the bracket's B, T, L, L1, W, W1, bore limits, recess and both sets of tapped holes.
- **Scaled:** the height of the bracket's bore axis (half of T).
- **Left out:** the screw and nut threads, journal end chamfers, center holes, drill points and drill depth beyond the thread.
- **Refused:** the alterations (retaining ring groove, flats, tapping, threaded ends, square chamfering, keyway) and anything not printed.
