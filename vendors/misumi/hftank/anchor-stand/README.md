# MISUMI anchor stands for aluminum extrusions

`misumi.hftank.anchor-stand` 0.1.0: steel stands that bolt an upright aluminum extrusion to the floor. The extrusion goes into the tube and is held by M6 set
screws. Source: MISUMI FA catalog 2019 US, p.2934. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Part number | Base | Anchor holes | Inside of the tube | M6 holes |
| --- | --- | --- | --- | --- |
| `HFTANK6-3030` | 150 x 150 | 4 | 31 x 31 | 4 |
| `HFTANK6-3060` | 150 x 150 | 4 | 62 x 31 | 6 |
| `HFTANK8-4040` | 170 x 170 | 4 | 41 x 41 | 4 |
| `HFTANK8-4080` | 170 x 170 | 4 | 82 x 41 | 6 |
| `HFTANM6-3030` | 150 x 37.4 | 2 | 31 x 31 | 4 |
| `HFTANM6-3060` | 150 x 68.4 | 2 | 62 x 31 | 6 |
| `HFTANM8-4040` | 170 x 47.4 | 2 | 41 x 41 | 4 |
| `HFTANM8-4080` | 170 x 88.4 | 2 | 82 x 41 | 6 |

`-SET` orders the set screws with the stand, for example `HFTANK6-3030-SET`; the stand stays the same.

## How the stand lies

The underside of the base is z = 0 and the open end of the tube points up. The wide side of the tube runs along X. On `HFTANM` the two anchor holes lie along Y.

## What is modeled

- **Printed and checked:** base, corners, anchor holes, tube, wall, heights and the places of the M6 holes.
- **Simplified:** the M6 holes have the nominal size and no thread.
- **Not modeled:** weld beads, set screws, anchor bolts. **Not checked:** mass, material and surface treatment.
