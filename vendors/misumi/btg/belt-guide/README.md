# MISUMI timing belt guides

`misumi.btg.belt-guide` 0.1.0: the plastic rails with a channel that carry a timing belt, without holes (BTG) and with one row of counterbored
holes (BTGZ). Source: MISUMI FA catalog 2019 US, p.1446. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`BTG<nominal>-<L>`, for example `BTG150-300`, and `BTGZ<nominal>-<L>-P<pitch>-H<number of holes>-K<screw>`, for example `BTGZ200A-1200-P160-H8-K5`.

| Field | Offered |
| --- | --- |
| nominal | 100, 150, 150A, 200, 200A, 250, 250B, 300, 400, 500; 100 only without holes |
| L | 200 to 1800 mm in 10 mm steps |
| P | hole pitch, 50 to 500 mm in 5 mm steps |
| H | 2 to 10 holes |
| K | 4, 5 or 6: the screw the counterbore fits |

That is 1,610 codes without holes and 1,515,834 with holes. The hole row stands in the middle of L, and the page asks for at least 8 mm from each end to
the first hole: L must be P x (H - 1) + 16 mm or more.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker. A code that lacks a hyphen is
answered with the code it stands for.

## What is modeled

The guide lies on its flat back at z = 0 and runs along X from x = 0; the channel is open toward +Z, y = 0 is the middle of the width.

- **Printed and checked:** channel width A, channel floor above the back B, overall width C, overall height D, channel depth E, length L; the through
  hole d, the counterbore d1 with its depth h from the channel floor, the pitch P and the equal distance F at both ends.
- **Left out:** the slope at both ends of the channel floor that leads the belt in. The page draws it without a size.
- **Not checked:** the tolerances (+-0.2 mm on the section, +-1.0 mm on L), the material and its thermal expansion.
