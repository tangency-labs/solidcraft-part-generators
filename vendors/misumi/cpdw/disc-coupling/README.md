# MISUMI disc couplings, clamping (CPDW, CPDT, CPDD, CPDS)

A shaft coupling of two clamp hubs and one or two stainless discs, for servo and stepping motor drives. Source: MISUMI FA catalog 2019 US,
p.1096.

## Ordering codes

`<type><D>-<d1>-<d2>` with d1 ≤ d2, for example `CPDW40-12-14`. `LDC` and `RDC` replace a listed bore by another size in 0.1 mm steps:
`CPDD40-LDC8.5-14`.

| Type | What it is | D |
| --- | --- | --- |
| `CPDW` | two discs with a spacer, short hubs of one diameter | 19, 25, 32, 40, 50 |
| `CPDT` | one disc, the same hubs | 19, 25, 32, 40, 50 |
| `CPDD` | two discs with a spacer, flanged hubs with a neck | 32, 40, 50, 63 |
| `CPDS` | one disc, flanged hubs with a neck | 32, 40, 50, 63 |

The bores of each D are the printed ones (`data/wt.csv`, `data/ds.csv`); the LDC and RDC ranges are in `data/ldc.csv`.

## What is modeled

The shaft axis is X, the d1 hub starts at x = 0.

- **Printed and checked:** D, L, l, l1, D1, d1, d2, the CPDW spacer bore d3, the clamp screw places F and G (or A) and the thread M.
- **Appearance, approximate:** the slit, screw head bores and seats, thread length, disc pack and spacer thickness, and the disc bores of the
  other types. Pins are not drawn. See `not_guaranteed` in `generator.toml`.
- **Not modeled:** keyways (`LK`, `RK`); their codes are refused. The keyless types of p.1097 are another generator's job.
