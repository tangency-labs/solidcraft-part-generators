# MISUMI toggle clamps: MC01, MC01H, MC04

Hold down toggle clamps from the 2019 US catalog p.1780-1781 and p.1790-1791, shown clamped. Two bodies: Main (base, arm, linkage, handle)
and Spindle (threaded bolt).

| Codes | Part | Design |
|---|---|---|
| MC01-1, -2, -2B, -3, -4, -10, -S1 to -S4 | horizontal handle, flange base | mc01-flange-clamp |
| MC01H-3, MC01H-4 | horizontal handle, high arm | mc01-flange-clamp |
| MC04-6 to -9, -S6 to -S8 | vertical handle, flange base | mc01-flange-clamp |
| MC04-1LS to -4LS | vertical handle, long arm, straight base | mc01-straight-clamp |

## Positions

Z up from the underside of the base. X along the arm: the arm points to -X, the handle of the horizontal types to +X. Y across; the base is
centered on X = 0 and Y = 0. On the long arm types the side plates stand on Z = 0 and their holes run along Y.

## What the page draws differently

- The heights 43 (MC01-2B) and 44 (MC01-3) are used as printed; the drawing shows about 38 and 49.
- MC04-6 prints 16.3 from the inner slot end center to the base edge; the drawing shows about 14.
- MC04-8: 52.2 and 10.8 add up to the printed reach 63 and meet at the bend of the arm, not at the slot end. The bend is not drawn. The slot
  position (11.6 from the base edge) is worked out from the reach, the arm width and the slot length 42.9, and is never checked.
- Open positions and linkage widths (for example 28, 18 and 3 on MC04-8, 16 and 6 on MC04-9) are not modeled.

## Appearance and limits

See `not_guaranteed` in generator.toml and the column `scaled` of data/*.csv. The linkage, the handle grip and the bolt heads and pads are
approximate.

Not made, endorsed or checked by MISUMI.
