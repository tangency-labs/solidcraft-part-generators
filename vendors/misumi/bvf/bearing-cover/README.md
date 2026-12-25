# MISUMI bearing cover plates

`misumi.bvf.bearing-cover` 0.1.0: plates that hold the outer ring of a ball bearing in its housing: standard covers, covers with a seat for an
oil seal, flat plates and plates with a pilot, round or square. Source: MISUMI FA catalog 2019 US, p.1058 and p.1059. Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Part | Code |
| --- | --- | --- |
| `BVFCC`, `BVFCCM`, `BVFCCS` | standard cover (p.1058) | `<type><No.>`: 10, 12, 15, 17, 20, 25, 30 |
| `BVFPC`, `BVFPCM`, `BVFPCS` | cover with seal and gasket (p.1058) | the same |
| `BVFCM`, `BVFCS` | flat, round flange (p.1059) | `<type><V>[-FC<n>][-MXC][-NC]` |
| `BVFS`, `BVFSM` | flat, square flange (p.1059) | `<type><V>[-FC<n>][-NC]` |
| `BVICM`, `BVICA` | with pilot, round flange (p.1059) | `<type><V>[-FC<n>][-MXC][-NC]` |
| `BVIS`, `BVISM`, `BVISA` | with pilot, square flange (p.1059) | `<type><V>[-FC<n>][-NC]` |

V is one of 4, 5, 6, 8, 10, 11, 12, 13, 15, 18, 20, 21, 23, 25, 26, 30, 32, 35, 40, 46, 47, 56 and 64. That is 249 codes without alterations,
for example `BVFCC10`, `BVFPC20`, `BVFS10` and `BVICA64`.

| Alteration | Meaning | Limits |
| --- | --- | --- |
| `FC<n>` | the V hole is blind, n mm deep from the side of the bearing | whole mm, 3 to T-1 |
| `MXC` | six mounting holes instead of four | round flange types only |
| `NC` | mounting holes of diameter d without counterbore | all types of p.1059 |

Alterations are written in the order of the page, as in `BVFCM10-FC3-NC`. Any other code is refused, in the same words from SolidCraft and from
the checker, and with the right code where there is one: `BVFCM10-NC-FC3` is answered with `BVFCM10-FC3-NC` and `BVFSM10-MXC` with
`BVFCM10-MXC`.

## What is modeled

The part lies along X. The outer face, where the screws go in, is x = 0; the face toward the bearing is x = T, and a pilot stands on it toward +X.

- **p.1058, printed and checked:** D, D2, dh, T, P.C.D., d2, d3, d4, t2, the 2 mm pilot and the 3 mm web; with seal also S1, S2, St, the 1 mm
  recess, and the gasket groove d5, d6 and 0.8 mm deep. The gasket is a body of its own with its printed sizes.
- **p.1059, printed and checked:** H, W, T, V, D, S, P.C.D., d, d1, h (=d), C0.5, and FC with its R0.5.
- **Mounting holes** stand on the center lines on p.1058 and on the diagonals on p.1059, as drawn. With `MXC` two of the six stand on the Z axis.
- **The V hole** is drawn at V + 0.2 mm, the middle of its printed limits +0.1/+0.3.
- **Square flanges** are a disk of diameter H with four flats at the distance W, so their corners are round, as drawn.
- **Not modeled:** the oil seal (no section with sizes on the page), the mounting screws, the max R0.5 between pilot and flange, and a chamfer
  along the four flats of the square flanges, which the page leaves open.

The full list is `not_guaranteed` in `generator.toml`.

## Other generators

Bearings that come with their housing are made by `misumi.bgb.bearing-housing`.
