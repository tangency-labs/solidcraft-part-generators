# MISUMI 90 degree V-guide

`misumi.bvgh.v-guide` 0.1.0: the wheels, bushings and tracks of the 90 degree V-guide, and the sets of a rail with one or two carriages. Source:
MISUMI FA catalog 2019 US, p.724 (units and wheels), p.725 (bushings, single-sided and double-sided tracks) and p.2378 (heads of the screws in
the sets). Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Part | Code | Example | No. | L | Codes |
| --- | --- | --- | --- | --- | --- |
| Wheel | `BVGH`, `BVGHS`, `BVGHT` + No. | `BVGH3` | 1, 2, 3 | - | 9 |
| Bushing, fixed or eccentric | `BVGBS` + No. + `-C` or `-E` | `BVGBS1-E` | 1, 2, 3 | - | 6 |
| Single-sided track | `BVGTNL`, `BVGTNSL` + No. + `-L` or, nickel plated, `BVGTNL` + No. + `-MTC` and L | `BVGTNL1-640`, `BVGTNL1-MTC740` | 1, 2, 3 | 90 to 1790 | 315 |
| Double-sided track | `BVGUR`, `BVGURS` + No. + `-L` | `BVGUR25-90` | 25, 44 | 90 to 1740 | 136 |
| Rail with one carriage | `BVGU` + No. + `-L` | `BVGU25-840` | 25, 25L, 44 | 90 to 1740 | 102 |
| Rail with two carriages | `BV2GU` + No. + `-L` | `BV2GU25-840` | 25, 25L, 44 | 140 to 1740; from 240 for 25L and 44 | 95 |

That is 663 codes. L goes in 50 mm steps. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from
the checker: a No., specification or length that is not listed, a length between two steps (with both neighbors), MTC on a type it is not printed
for. A code that lacks a hyphen, its length or its specification is answered with the right code.

The page prints `BV2GU` sets from L 90. On the shortest rails the wheels of two carriages do not all stand on the rail, so `BV2GU25-90` and the
25L and 44 sets below 240 mm are refused.

## What is modeled

- **Wheel:** one ring about the X axis, the middle of the V at x = 0. Checked: A, B, d and D against their limits, MDW Inside, MDW Outside, both
  45 degree flanks and bevels on each half.
- **Bushing:** axis X, the end face of the head at x = 0. `-C` has a round head and a centered bore; `-E` has a hexagon head, and its bore lies X above
  the shank axis (+Z), toward a corner of the hexagon. Checked: L, l1, D, B, d against its limits, X.
- **Single-sided track:** along X, bottom at z = 0, the 90 degree edge up, the lip at the front (-Y). Checked: L, E, F, G, J, MD, B1, D, N, P and
  every hole.
- **Double-sided track:** along X, underside at z = 0, edges at -Y and +Y. Checked: L, W, W1, T, d, N, P and every hole.
- **Sets:** rail, plates, wheels, bushings and screws as separate bodies. Fixed bushings are at +Y, adjusting bushings at -Y. Checked: the rail as
  above; the plate with A, B, E, F, H, X1, X2, Y1, Y2 and all ten holes; every wheel, bushing and screw.

## What is approximate or left out

- The round nose of the single-sided tracks is scaled from the drawing (0.2, 0.4 and 0.4 mm below the 90 degree point).
- The land K of the wheel is printed as 0.229 mm for all sizes, but A, MDW Inside and MDW Outside give 0.228, 0.203 and 0.305 mm. These three are kept.
- Threads are plain holes of the nominal diameter. Balls, inner rings, shields, washers, hexagon sockets and the bushing chamfers are not modeled.
- The place of the carriages on the rail and the 5 mm between two of them are an illustration.
- The adjusting bushings are turned so that the wheel axes lie on the printed Y2; the wheel axes move along the rail by X.
