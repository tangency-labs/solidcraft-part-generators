# MISUMI casters

`misumi.ckz.caster` 0.1.0: plate mount casters for super heavy loads (CKZJ swivel, CKZK fixed), low profile swivel casters (CGZJ) and
screw-in swivel casters (CSTUN, and CSTUNS with a brake). Source: MISUMI FA catalog 2019 US, pp.3140 and 3141. Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<wheel material>`, for example `CKZJ65-P`: swivel plate caster, 65 mm phenol wheel. The screw-in types add the thread
letter to D: `CSTUN75B-R` is a 75 mm rubber wheel on an M16 stud (A is M12).

| Types | D | Wheel material | Codes |
| --- | --- | --- | --- |
| `CKZJ` | 50, 65, 75; 80, 100 | H, P, N, D; N only at 80 and 100 | 14 |
| `CKZK` | 50, 65, 75 | H, P, N, D | 12 |
| `CGZJ` | 50, 65, 75 | P, N, D | 9 |
| `CSTUN`, `CSTUNS` | 50A, 50B, 65A, 65B, 75A, 75B | R | 6 each |

H reinforced plastic, P phenol, N MC nylon, D electrically conductive MC nylon, R rubber.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker, and with the
near code when there is one (`CKZJ80-H` names `CKZJ80-N`, `CSTUN50-R` names `CSTUN50A-R` and `CSTUN50B-R`).

## What is modeled

The mounting face is at z = 0 and the wheel hangs below it. The swivel axis is Z. The wheel trails toward -X by E; its axle runs along Y.

- **Printed and checked:** H, D, B, E; for the plate casters A (along X), C (along Y), t, the four holes d at F (along X) by G (along Y);
  for the screw-in casters M, l, the hexagon b (flats facing +Y and -Y) and t. C and G are A and F where the page prints a dash.
- **Scaled:** the thread length on the screw-in stud.
- **Approximate:** plate outline, fork, swivel race, axle, wheel edge chamfers, brake lever (on the -Y side, CSTUNS only).
- **Text only:** swivel radius r, allowable load, materials, surface treatment, wheel color.

## Left out

`CLTUN` and `CLTUNS` (p.3141, screw-in "fit" casters) are refused as not modeled: their drawings dimension the hexagon b and t, but
their table gives neither. The mass is not stated: the page's weight comparison table and its mass column give different figures.
