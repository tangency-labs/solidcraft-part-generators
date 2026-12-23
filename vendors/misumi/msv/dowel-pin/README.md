# MISUMI dowel pins

`misumi.msv.dowel-pin` 0.1.0: the oversized dowel pins of pp.2450 and 2451. Source: MISUMI FA catalog 2019 US (drawings, size tables,
notes). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, both as printed, for example `MSV2-6` or `MSTM8-30`. 354 codes.

| Types | What it is | Material | D | D tolerance |
| --- | --- | --- | --- | --- |
| `MSV`, `MSVC` | solid, chamfered at both ends | 52100, 440C | 2 to 10, 1 to 10 | +0.002/0 |
| `MSTP`, `MSTPC`, `MSTPCS` | one end tapped and rounded, the other chamfered, air vent flat | 52100, 440C, 304 | 5 to 16, 13, 8 | +0.010/+0.005 |
| `MST`, `MSTM`, `MSTMS` | one end tapped, both ends chamfered, air vent flat | 52100, 52100, 440C | 5 to 20, 20, 10 | p6, m6, m6 |
| `THS`, `THSS` | one end tapped, 2 mm through hole, both ends chamfered | 52100, 440C | 6 to 12 | p6 |
| `MTT` | taper pin 1:50, one end tapped, crowned end | W1-9 | 8 to 16 | +0.02/0 |

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D or an L that is
not listed (with the printed list). A code that lacks a hyphen is answered with the code it stands for.

`MSTPCS6-10` is left out: its table prints a thread depth of 8 without the asterisk, and the footnote under it says 6 when D = 6 and
L = 10.

## What is modeled

A pin along the X axis. x = 0 is the end drawn on the left: the `l2` end of MSV and MSVC, the tapped end of every other type.

- **Printed and checked:** D (at its nominal value), L, the 15 degree chamfer of length `l1` at x = L, the chamfer of length `l2` at x = 0,
  the thread M x P and its depth `l` (6 for D = 6 with L = 10, where the footnote says so), the air vent flat 0.15 mm deep, the 2 mm through
  hole, the taper 1:50 and the crown R = D. D of MTT is at the small end, and L ends where the crown starts.
- **Drawn like the 15 degree end:** the `l2` chamfer of MSV and MSVC.
- **Approximate:** the slope of the `l2` chamfer of the tapped types (scaled from the drawing, `data/l2_chamfer.csv`), the end radius of
  MSTP types (0.1 mm of the printed R0.1~0.2), the tap drill under the cosmetic thread.
- **Left out:** the pilot hole and drill point beyond `l` (no size printed), the identification groove and mark of MST, MSTM and MSTMS.
- **Not checked:** tolerance classes, surface roughness, material and hardness.

The catalog notes that `l1` and `l2` may become larger than printed through polishing.
