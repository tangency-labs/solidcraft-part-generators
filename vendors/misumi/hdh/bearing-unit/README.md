# MISUMI cast bearing units (HDH, HDF, HDHCP, HDMC, HDTKP)

Cast iron pillow block units with a set screw bearing, 2019 US catalog p.1052 and p.1053.

| Type | Unit | D |
|---|---|---|
| HDH | diamond flange, two holes | 12 15 17 20 25 30 35 40 45 50 |
| HDF | square flange, four holes | 12 to 50 |
| HDHCP | compact diamond flange | 12 15 17 20 25 30 |
| HDMC | round flange with a pilot | 12 to 50 |
| HDTKP | take-up unit with guide grooves | 12 to 50 |

Code: `<type><D>`, for example `HDH20`, `HDF25`, `HDMC20`, `HDTKP15`. No alteration is printed.

## Where the part sits

The shaft axis is Z. The set screw collar points to +Z. On the flanged units the mounting face is z = 0 and the pilot of HDMC
lies below it. HDTKP is centered on z = 0 and its adjusting lug points to +X.

## What is checked and what is not

Checked: the printed sizes of each row, on the features of the built part. Not checked: the cast contour, the bearing
sections and diameters, and the set screw placement, which are approximate. `generator.toml` lists them under `not_guaranteed`.

## Shape revisions

A saved unit never changes shape by itself; enter the code again for the newest shape (`docs/designs.md`, "Shape revisions").

- **2** (0.2.0): HDH, HDF, HDMC and HDTKP 12, 15 and 17 have the bearing and housing diameters of size 20, and HDHCP 12 and 15 those of
  size 17. The catalog prints one housing and one bearing width for all of them, so only the bore differs. Before, each bore was scaled on its
  own, and the small sizes had a bearing that was too small: HDH12 had 29.5 mm outside diameter, now 47.1 mm. These diameters are
  scaled from the drawing in both revisions, not printed. No printed size changed.
  HDF25 to HDF50 have smaller bearing, inner ring and housing diameters: the catalog prints L twice on the front view, and the drawn height
  gives a smaller scale than the drawn width. HDF25 had a bearing of 57.5 mm outside diameter, now 54.6 mm.
- **1**: the shape as first released.
