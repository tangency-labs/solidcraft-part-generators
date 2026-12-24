# MISUMI shouldered locating pins with a selectable tip, threaded and set screw flat

`misumi.slan.shouldered-pin` 0.1.0, from the MISUMI FA catalog 2019 US, pp.1650 and 1651. Every data row in `data/` cites it. Not made, endorsed
or checked by MISUMI.

## Codes

| Form | Types |
| --- | --- |
| `SLANAA6-P6.8-B14-L8-A30-E2` | threaded: SLAN, TSLAN, R-SAN, D-SAN |
| `SLATAB8-P7.5-B15-A60` | set screw flat: SLAT, TSLAT, R-SAT, D-SAT; L is fixed by D and not part of the code |

After the type: A round or D diamond, then the tip: A tapered (with `-E`) or B tapered and rounded (without). A D of 10T has the longer thread
(threaded) or the shorter shank (set screw). One alteration may follow: `-KC` (flange flat on top, diamond), `-KD` (flange flat, round), `-SC`
(two wrench flats), `-MC<size>` (smaller thread) or `-FC<length>` (another thread length), the last two on threaded types.

## What is modeled

The pin lies on the X axis, mounting end at x = 0, tip toward +X. Diamond lands face +Z and -Z; the flange flat of the diamond and of KD faces
-Y, that of KC +Z. On the set screw types the neck is D wide at the free end's land and narrows to d at the shank.

- **Printed and checked:** D, P, L, B, l1, E or R, A, W, the 60 degree flats, H and its flats, d, the thread and its length, the volume.
- **Inside a printed reference range:** the relief at the flange (0.5 to 1 long, 0.05 to 0.15 under P). The place inside the range is chosen.
- **Not drawn:** center holes, the chamfer of the mounting end, the relief under the flange and the undercut behind the thread. On the types with
  an undercut the usable thread is shorter than l1.
- **Refused:** MK and RTC (the page prints no position for them), two alterations together, and MC sizes other than M3, M4, M5, M6, M7, M8, M10, M12, M14 (the page prints a range, no list).
