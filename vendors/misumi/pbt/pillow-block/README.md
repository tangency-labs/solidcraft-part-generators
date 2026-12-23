# MISUMI cast pillow blocks and diamond flange units (PBT, PBR, HBT, HBR, PDR, PDB, PDRCP)

Bearing units with set screws or an eccentric ring, 2019 US catalog p.1050 and p.1051.

| Type | Unit | Bearing | D |
|---|---|---|---|
| PBT | die cast pillow block, two round holes | two set screws | 10 12 15 17 20 25 30 |
| PBR, PBRS | the same; PBRS plated | eccentric ring | 10 12 15 17 20 25 30 |
| PBRSX | the same in stainless steel | eccentric ring | 10 12 15 17 20 25 |
| HBT | diamond flange, two holes | two set screws | 10 12 15 17 20 25 30 |
| HBR | the same | eccentric ring | 8 10 12 15 17 20 25 30 |
| HBRS | the same, plated | eccentric ring | 10 12 15 17 20 25 30 |
| HBRSX | the same in stainless steel | eccentric ring | 10 12 15 17 20 25 |
| PDR | cast iron pillow block, two slots | two set screws | 12 15 17 20 25 30 35 40 45 50 |
| PDB | cast iron block, two tapped holes in the base | two set screws | 12 15 17 20 25 30 35 40 45 50 |
| PDRCP | compact cast iron pillow block, two slots | two set screws | 12 15 17 20 25 30 |

Code: `<type><D>`, for example `PBR15`, `HBT15`, `PDR15`, `PDRCP12`. No alteration is printed. The flanged, pilot and take-up units of
the next pages are `misumi.hdh.bearing-unit`.

## Where the part sits

Pillow blocks: the shaft axis is X, the set screw collar points to +X, the base is z = 0, the length L runs along Y and the bearing
center is x = 0. Diamond flanges: the shaft axis is Z, the collar points to +Z, the mounting face is z = 0 and the ears run along Y.

## What is checked and what is not

Checked: the printed sizes of each row, on the features of the built part, and the set screw and base threads. Not checked: the cast
contour, the bearing sections and diameters, and the set screw placement, which are approximate. The through hole of the eccentric ring is
left out because the page gives no size for it. `generator.toml` lists all of this under `not_guaranteed`. Load ratings, tightening
torque and mass are on the catalog page and are not stored.
