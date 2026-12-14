# HIWIN AG angle linear guideway

AG matched sets from HIWIN catalog G99TE24-2410, chapter 2-12: X rails below, Y rails above at a right angle, and at every
crossing one cross-shaped block that rides on both.

```
AG25H2R1000/R1000Z0PII
AG 25 H   2 R 1000 / R 1000 Z0 P II
   |  |   | |  |     |  |    |  | +-- rails per axis (Roman numeral)
   |  |   | |  |     |  |    |  +---- accuracy P
   |  |   | |  |     |  |    +------- preload Z0, ZA or ZB
   |  |   | |  |     +--+------------ Y rail: mounting and length
   |  |   | +--+--------------------- X rail: mounting and length
   |  |   +-------------------------- blocks per rail (1 or 2)
   |  +------------------------------ load type C or H (no AG20C)
   +--------------------------------- size 20, 25, 30
```

## What is modeled

- **Rails**: the drawn side profile, printed WR and HR, counterbored holes (d, D, h) at the printed pitch and 20 mm end distance.
- **Blocks**: the square body (L1, between H1 and H - H1), the two rail channels, four end caps per block pair of carriages (L, L2),
  the center tab on each cap (C3), mounting holes on all four faces (M, l, B, C, C1, C4), the K1 and K2 screws, the end ports (H2)
  and the grease nipples (G).
- **Grid**: n blocks per rail and n rails per axis give n x n blocks named `Block 1` to `Block 4`, on `X rail 1..2` and `Y rail 1..2`.

## What is refused

Bottom-mounted (T) rails (their dimensions are in the HG chapter), special (E) blocks and rails, dust protection and lubrication
options, more than two blocks per rail, rails per axis different from blocks per rail, lengths off `L = (n-1)P + 40`, lengths
above 1200 mm, and rails too short for the blocks. Standalone block or rail codes are not published: AG sets are matched.

## Designs

One design per model (`parametric/ag-20h`, `ag-25c`, `ag-25h`, `ag-30c`, `ag-30h`), each with two configuration rows: `N1` and `N2`.

## Conflicts

The table prints H2 and H3, which locate the same end port from the two rail bases, so they should add up to H. They do not for
any size. The model follows H2 and every H3 row is shown as CONFLICT. See `data/conflicts.csv`.

Seals, balls and retainers are not modeled. See `not_guaranteed` in `generator.toml`.
