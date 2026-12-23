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
