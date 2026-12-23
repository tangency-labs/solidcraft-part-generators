# MISUMI counterbored urethane bumpers and their collars

`misumi.azf.counterbored-bumper` 0.1.0: round urethane bumpers with a counterbored screw hole, used as machine feet, and the flanged metal collars for
the screw. Source: MISUMI FA catalog 2019 US, p.2580 and p.2581. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

A bumper is `<type>-D<D>-V<V>-H<H>-G<G>-L<L>`, with `-N` (natural color) or `-B` (black) at the end where the color is selectable:
`AZFS-D22-V5-H10-G10-L38-N`, `ZVULFH-D22-V5-H10-G10-L38`. A collar is its type and No.: `AZC4A`.

| Types | Material | Hardness | Color | Page |
| --- | --- | --- | --- | --- |
| `AZFS`, `AZFH` | ether polyurethane | Shore A95, A90 | `N` or `B` | 2580 |
| `AZFM`, `AZFL`, `AZFY` | ester polyurethane | Shore A70, A50, A30 | `N` or `B` | 2580 |
| `AZAH`, `AZAM` (precision grade) | ether, ester polyurethane | Shore A90, A70 | `N` or `B` | 2580 |
| `AZFHE`, `AZFME`, `AZFLE` | antistatic polyurethane | Shore A90, A70, A50 | gray, no letter | 2580 |
| `AZFAN` | low rebound urethane | Shore A70 | gray, no letter | 2580 |
| `ZVULFH`, `ZVULFM` (D up to 80, L up to 50 mm) | Vulkollan | Shore A92, A68 | beige, no letter | 2581 |
| `AZEFH`, `AZEFM` | abrasion resistant urethane | Shore A90, A70 | dark brown, no letter | 2581 |
| `AZFHH` | heat resistant urethane | Shore A90 | brown, no letter | 2581 |

All bumper sizes are whole millimeters:

| D | V | H | L |
| --- | --- | --- | --- |
| 8 to 15 | 2 to 10 | from 3, less than L | 6 to 80 |
| 16 to 30 | 2 to 16 | from 3, less than L | 6 to 80 |
| 31 to 45 | 5 to 25 | from 5, less than L | 10 to 150 |
| 46 to 60 | 5 to 30 | from 5, less than L | 25 to 150 |
| 61 to 80 | 5 to 70 | from 5, less than L | 25 to 200 |
| 85 to 100, in 5 mm steps | 5 to 70 | from 5, less than L | 25 to 200 |

G is 3 to 90 mm: at most D - 4 when L - H is 30 mm or less, at most D - 6 when it is more. With V 2, H is at most 50 mm.

The collars are `AZC` (carbon steel, black oxide), `AZM` (carbon steel, electroless nickel plating) and `AZS` (304 stainless steel) in No. 3, 4, 4A, 5, 6,
8 and 8A; No. 10 is sold as `AZC10` only.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code when there is
a near one (a missing hyphen, a missing or an unneeded color letter, `AZM10`). `codes.txt` builds every D range at its corners, every type and every collar.

## What is modeled

Both parts lie along the X axis from x = 0.

- **Bumper:** the through hole V opens at x = 0 and the counterbore G at x = L. **H is the material under the counterbore, not its depth**: it runs from
  x = 0 to the floor of the counterbore, which is L - H deep. A foot is screwed on through the open counterbore, with the H end against the machine.
- **Collar:** the flange, diameter h and thickness T, starts at x = 0; the sleeve, diameter D and length H, follows. The bore d runs through. L is T + H.
- **Printed and checked:** every letter above, each on the feature its lines end at and at its own end of the part, and the volume they give.
- **Drawn at the nominal value:** the printed tolerances are listed in the check and are not modeled.

Left out because the pages print no size for it: any chamfer, radius or edge break. Both drawings show sharp edges. Material, hardness and color are text.

`misumi.scs.collar` is another part: shaft collars that clamp on a shaft.
