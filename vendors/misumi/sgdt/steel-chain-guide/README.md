# MISUMI steel chain guides

`misumi.sgdt.steel-chain-guide` 0.1.0: the hard chrome plated steel bars a roller chain slides on, without holes, tapped in the side or in the back, or
with counterbored holes in the side. Source: MISUMI FA catalog 2019 US, p.1534. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`SGDT<No.><hole machining>-<L>`, for example `SGDT50ST-500`. The number is the chain number.

| Field | Offered |
| --- | --- |
| No. | 40, 50, 60 |
| hole machining | N none, ST tapped in the side, HT tapped in the back, Z counterbored in the side |
| L | 300, 500, 1000 mm; the number of holes and their places follow from L |

That is 36 codes, and `codes.txt` builds all of them. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft
and from the checker. A code that lacks the hyphen is answered with the code it stands for.

## What is modeled

The guide runs along X from x = 0; the back is z = 0 and the chain runs on the top at z = H. The holes in the side open toward -Y.

- **Printed and checked:** width A, height H, length L, the slopes at both ends of the top (15 mm long, 30 degrees), the hole places X and Y; for ST and Z
  the height H/2; for ST and HT the thread M and its depth M x 1.5; for Z the through hole d1, the counterbore d2 and its depth Z1. The side tapped hole of
  No.40 goes through, as the page says.
- **Approximate:** the tap drill diameters, which the page does not print, and the flat end of the tapped holes: the drill point is drawn without a size.
- **Drawn without a number:** the back tapped holes stand in the middle of A.
- **Not checked:** the material and the plating.
