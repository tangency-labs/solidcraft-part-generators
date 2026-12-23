# MISUMI motor joint units for AC servo motors (BJS, BJSM)

The frame that joins a ball screw's fixed end to an AC servo motor, with the support unit installed. Source: MISUMI FA catalog 2019 US,
p.811.

## Ordering codes

`<type><No.>`, for example `BJS8A` or `BJSM20A`.

| Type | Support unit surface | No. |
| --- | --- | --- |
| `BJS` | black oxide | 8A, 8B, 10A, 10B, 12A, 12B, 12C, 15A, 20A, 20B |
| `BJSM` | electroless nickel | 10B, 12B, 12C, 15A, 20A, 20B |

Not made: No. 15B. p.811 prints W1 70 for it, equal to its pilot bore D1 70, so the motor wall would have no sides.

The screw axis is X, z = 0 is the axis and the underside of the frame is at z = -E. The support unit is on the x = 0 side; the motor
mounts on the face at x = B1.

No. 20A has a 56 x 16 counterbore in the motor wall, opening toward the screw side. The inset that draws it is labeled BJS20A;
BJSM20A, with the same table row and main body, gets it too.

The support unit is its envelope only, and the collar and bearing nut are not modeled. See `not_guaranteed` in `generator.toml`.
