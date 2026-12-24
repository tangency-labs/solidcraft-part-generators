# MISUMI sensor brackets, flag rods and disc flags

Brackets for proximity sensors and the flags they detect, from MISUMI's 2019 US catalog p.2166 and p.2167. Every data row in `data/` cites
its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

| Code | Part | Offered |
| --- | --- | --- |
| `SBRK4-<M>` | bracket for a threaded sensor, M x 1.0 | 8, 12 |
| `DSB<M>` | bent bracket for a flag rod | 10, 12, 16 |
| `DGSF<M>-<L>` | plain pole with 45 mm of thread beyond L | M 10, 12: L 50 to 500; M 16: L 50 to 600, in 5 mm steps |
| `DGM<M>-<L>` | threaded rod | M 10, 12, 16; L 50 to 400 in 5 mm steps |
| `DGMS<M>-<L>-<S>` | threaded rod with wrench flats S from one end | as DGM; S 0 to L - 10 in 1 mm steps |
| `DSS<D>-<d>` | disc with a plain bore and two set screws | 25-8, 30-10, 40-12, 40-16, 50-12, 50-16 |
| `DMG<D>-<M>` | disc with a tapped bore and two set screws | 25-8, 30-8, 30-10, 40-12, 40-16, 50-12, 50-16 |
| `DMGFS<D>-<M>` | the same with a thin flange | 40-12, 50-12, 50-16 |
| `DSG<D>-<d>`, `DMS<D>-<M>` | clamping disc with a slit, plain or tapped bore | 40-12, 40-16, 50-12, 50-16 |
| `DMSL<D>-<M>` | clamping disc, its screw head seat closer to the slit | 50-12, 50-16 |

A `K` before the rod types is black oxide.

## The models

- **SBRK**: X across the front, Y the depth of 8, Z up from the underside.
- **DSB**: X from the free end of the foot (0) to the back of the upright (35), Y the width, Z up.
- **Rods**: X along the rod. The thread of DGSF is at the +X end; S of DGMS starts at x = 0. The wrench flats face +Y and -Y.
- **Discs**: Z is the axis, z = 0 to 14. The two set screws are on +Y and -Y, the flange of DMGFS is at z = 0. The slit opens toward -Y; the
  head of the clamp screw sits on +X, its thread on -X.

The threads are cosmetic. The counterbore and the passage of the clamp screw are scaled from the drawing, because the page prints no diameter.
Not modeled: end chamfers of the rods, thread run-outs, set screws, brass balls and clamp screws.

## Refused

- `DSG30-10`, `DMS30-10`, `DMS50-12` and `DMSL50-12`: scaled from the drawing, the passage of the clamp screw would be smaller than the screw.
- Sizes that are not in the tables, L outside the printed range or not in 5 mm steps, S beyond L - 10. The refusal names what is printed.
