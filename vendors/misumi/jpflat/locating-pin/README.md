# MISUMI flat head locating pins, press fit

`misumi.jpflat.locating-pin` 0.1.0, from the MISUMI FA catalog 2019 US, pp.1586 and 1587. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPDA8-12`, `JPDPA8-12` | JP, GJP, BJP, SJP, HJP, CJP | P from the printed list; L and B fixed by D |
| `JPDC10-14.01`, `SJPDPC10-14.01` | JP, GJP, BJP, SJP, HJP, CJP | P in 0.01 steps; L and B fixed by D |
| `CFPDC12-P15.97-L12-B3.5` | FP, GFP, BFP, SFP, HFP, CFP | P, L and B in the printed ranges, with DC or DPC |

DA and DC have a shank of tolerance m6, DPA and DPC of p6. The page offers no SJPDA and SJPDPA of D 13 and 20 and no CJPDA and CJPDPA of D 20.

One of three alterations may follow:

- `-MH`: a tapped hole in the head end, M4 6 deep for D 12 and 13, M6 9 deep for D 16 and 20; B at least the depth plus 4.
- `-RC`: a radius of 0.5 at the shoulder instead of the relief; P-D 2 or more.
- `-CN`: a chamfer of 0.5 or less on the head end; D 3 or more. It is drawn as 0.5.

## What is modeled

The pin lies on the X axis, shank end at x = 0. L ends at the shoulder, B at the head end, so the pin is L + B long. C is on both ends.

- **Printed and checked:** D, P, L, B, C, the R0.5 of RC, the thread of MH and its depth, and that the CN chamfer is not over 0.5.
- **Appearance:** the tap drill diameter.
- **Not drawn:** the relief at the shoulder, the center holes and the identification groove (no size printed), the insertion guide of the p6 pins (a
  tolerance step) and the drill point of MH.
