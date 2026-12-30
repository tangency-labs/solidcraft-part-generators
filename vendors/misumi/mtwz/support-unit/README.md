# MISUMI lead screw support units (MTWZ, MTUZ)

The fixed side unit MTWZ with two bearings, alone or with its stop plate (MTWZ-S) or its stop plate with an indicator mount (MTWZ-CP
compact, MTWZ-LP large), and the support side unit MTUZ. Sizes Q 8, 10, 12 and 15, from the public 2019 US catalog, pp.822 and 823.

## Codes

- `MTWZ15`: fixed side unit with collar and bearing nut.
- `MTWZ-S15`, `MTWZ-CP15`, `MTWZ-LP15`: with the stop plate. The large mount (LP) is for Q 12 and 15.
- `-SET` adds the support side unit: `MTWZ-CP15-SET`.
- `MTUZ15`: support side unit alone.

## What is modeled

The shaft runs along X with the lead screw at -X; the base is at Z = 0 and the shaft at height h. Housings with their two vertical
mounting holes, the bearing seat, the two M6 holes (12 deep, from the stop plate face), bearings as plain rings, collar, and the stop
plate with its counterbored holes, split clamp slot, M6 clamp screw holes (tapped on the right seen from the plate end) and side relief.

The length of the clamp screw thread is worked out from the catalog drawing and is not printed as a value. The thread lines reach from the side
face to the slit: (52 - 2) / 2 = 25 mm on the large plate (LP), (33 - 2) / 2 = 15.5 mm on the others. The page draws the same lines on
both sides of the slit; that only the side the M6 points at is tapped is our reading of how the clamp works.

Several details are not dimensioned in the catalog and are approximate; see `generator.toml`.

Not made, endorsed or checked by MISUMI.
