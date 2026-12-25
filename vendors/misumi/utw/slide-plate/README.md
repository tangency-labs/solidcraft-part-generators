# MISUMI oil free slide plates, 5 mm

`misumi.utw.slide-plate` 0.1.0: 5 mm thick copper alloy slide plates with embedded solid lubricant (UTW). Source: MISUMI FA catalog 2019 US, p.735.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI. The `STRL` plates are `misumi.strl.slide-plate`.

## Codes

`UTW<W>-<L>`, for example `UTW75-100`: W 75 wide, L 100 long.

| W | L | Holes |
| --- | --- | --- |
| 28, 38 | 50, 75, 100, 150 | 2, and 3 for L 150 |
| 48 | 75, 100, 125, 150 | 2, and 3 for L 150 |
| 75 | 75, 100, 125, 150 | 4, and 6 for L 150 |
| 100 | 100, 125, 150 | 4, and 6 for L 150 |

Any other code is refused with the reason, in the same words from SolidCraft and the checker. A code that lacks its hyphen is answered with the code
it stands for.

## What is modeled

A plate as the plan view shows it: L along X, W along Y, the countersunk face on top.

- **Printed and checked:** L, W, the thickness, the number of holes, their pitches, 15 mm from the end, the 10 mm hole and its 18 mm countersink,
  the rounded edges R1 around the top face and the chamfers C0.5 around the bottom face.
- **Drawn without a number:** the holes are centered in W, and with two columns in L.
- **Left out:** the plugs of solid lubricant, which are drawn without a size, and the included screws.
- **Not checked:** tolerances, surface roughness and material.
