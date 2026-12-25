# MISUMI grooved gibs

`misumi.sgra.gib` 0.1.0: steel gibs with a guide groove along their length (SGRA and SGRB). Source: MISUMI FA catalog 2019 US, p.737. Every data row
in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><B>-<A>-<S>`, for example `SGRA40-50-12`: B 40 wide, A 50 long, groove S 12 deep.

| Type | Mounting holes |
| --- | --- |
| `SGRA` | four counterbored holes, screwed from the back |
| `SGRB` | four threads in the grooved face, and two counterbored holes in the groove |

| B | A | S | W | T |
| --- | --- | --- | --- | --- |
| 40 | 40, 50 | 12 | 16 | 20 |
| 50 | 50, 60 | 15, 20 | 20 | 30 |
| 60 | 60, 80, 100 | 15, 20 | 30 | 30 |
| 80 | 80, 100, 120 | 20, 25 | 40 | 40 |

One alteration may follow: `-SC<depth>` makes the groove another whole number of millimeters deep (1 to 21 for B 50 and 60, 1 to 28 for B 80, not
for B 40), as in `SGRA80-100-25-SC10`; `-NC` adds two dowel holes. The page shows no code with both, so that is refused.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. A code that lacks one hyphen is
answered with the code it stands for.

## What is modeled

A block as the front view shows it: A along X, B along Y, the grooved face on top.

- **Printed and checked:** A, B, T, the groove W and S against their printed limits, X at both ends, Y, d1, d2, h, the threads M with their depth
  M x 2, SC, and the diameter and row of the NC dowel holes. The check also names the sides: the SGRA counterbores open to the back, the SGRB ones to
  the groove floor.
- **Drawn at the middle of the limits:** W + 0.1 and S + 0.1 mm, because the limits +0.05 to +0.15 leave out the nominal value. SC has no printed
  limits and is drawn at its nominal value.
- **Drawn without a number:** the NC dowel holes sit in the middle of A. The groove and the hole rows are centered in B.
- **Largest printed value:** the four corners, C0.5 or less, are drawn C0.5.
- **Approximate or left out:** tap drills, the drill beyond the thread depth, the radius of 0.2 mm or less in the groove.
- **Not checked:** other tolerances, surface roughness, material, hardness and surface treatment.

The plates that cover these gibs are `misumi.sgcb.gib-cover`.
