# MISUMI compact mounts for aluminum extrusions

`misumi.hnfjn.compact-mounts` 0.1.0. Source: MISUMI FA catalog 2019 US, pp.2930-2931 (`2019_US_2930_001.pdf`). Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Part | Sizes |
| --- | --- | --- |
| `HNFJN<D>-<M>-<A>` | leveling mount, swivel pad | D 28, 38, 48, 58; M 8 or 12 as printed; A 20/50/100 (M8), 30/80/100 (M12) |
| `HNFJR<D>-<M>-<A>` | leveling mount, ball joint pad | the same sizes |
| `SQCM<No.>` | caster kit for doors: plate and swivel caster | 6, 8 |
| `HFDANK<No.>[-SET\|-SST]` | space saving anchor foot | 6, 8 |

`HFSANK` and `HFSANKW` are refused: the page draws them only as isometric sketches, without the plate shapes or the positions of the slot
and the anchor hole across the width.

## What is modeled

- **Leveling mounts:** axis along Z, pad bottom at z = 0. The pad, the lower hexagon (l1 thick, B across the flats) with its top at H,
  the stud of length A above it with a cosmetic thread, and the loose nut (l2, B) as a second body.
- **Door caster:** the back face of the upright at x = 0, the bottom face of the leg at z = 0, the leg toward +x; the two holes, the
  stud up through the leg, and the swivel caster below with its wheel bottom at -H.
- **Anchor foot:** the back face at x = 0, the foot toward +x, the floor at z = 0: upright, slope, foot, slot with its flat, both holes.

## Notes printed on the pages

- p.2930: the leveling mounts go into the end of an extrusion that has one tapped hole, not one with several tapped holes.
- p.2931: "Not applicable to HFS8-45" stands under the HFDANK table (no row there carries the asterisk).

## Approximate, and not checked

See `generator.toml` `not_guaranteed`: the pad outline, the caster, the nut place, and on the anchor feet every number in
`data/anchor-drawn.csv`.
