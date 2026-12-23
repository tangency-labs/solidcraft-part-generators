# MISUMI shaft collars for bearing fixing, set screw type

`misumi.scsbr.bearing-fixing-collar` 0.1.0: a collar with a shoulder that holds a bearing inner race, fixed to the shaft by two set screws.
Source: MISUMI FA catalog 2019 US, p.344 (drawings, type table, size table, notes). Every data row in `data/` cites it. Not made, endorsed
or checked by MISUMI.

## Codes

`<type><D>-<Ds>[-YC]`, for example `SCSBS12-18`: shaft 12, shoulder 18. `-YC` is the set screws with a thread locking coating.

| Short shoulder | Long shoulder | Material and surface |
| --- | --- | --- |
| `SCSBR` | `SCSBS` | 1045 carbon steel, black oxide |
| `PSCSBR` | `PSCSBS` | 1045 carbon steel, electroless nickel plating |
| `SSCSBR` | `SSCSBS` | 304 stainless steel |
| `SCSRAW` | `SCSSAW` | 2000 series aluminum, clear anodize |

D is 3 to 40. Only the sizes with a dot in the size table are made. The short shoulder types have no D 17, 35 or 40 (printed in
brackets), the aluminum types have no Ds marked `*` and no `-YC`, and a few other cells are dashes. D 5 Ds 8 is marked `*` but also
has dots under the aluminum types; the page disagrees with itself there, so `SCSRAW5-8` and `SCSSAW5-8` are not offered. A code that is not offered is refused
with the reason and the codes offered for that size, in the same words from SolidCraft and from the checker.

## What is modeled

The collar axis is Z. The flat face is at z = 0, the D1 body runs to z = b and the shoulder from there to z = B (short) or B1 (long).

- **Printed and checked:** D1, b, B or B1, the shoulder Ds, the bore (D + 0.03), the C chamfers on both edges of the D1 body and both ends
  of the bore (0.5 up to D 25, 1 from D 30), and two set screw threads M, radial at b/2.
- **From the drawing, not checked:** the two screws are 90 degrees apart (modeled toward +X and +Y). No number is printed, so the check
  reports the angle as a GAP row.
- **Approximate:** the tap drills under the cosmetic threads.
- **Left out:** the unsized chamfer the drawings show on the outer edge of the shoulder, the set screws and the thread locking coating.
- **Not checked:** tolerances, squareness, surface roughness, material and surface treatment.
