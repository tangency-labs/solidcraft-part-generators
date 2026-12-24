# MISUMI clamping screws and long-lock screws

`misumi.rsm.clamping-screw` 0.1.0: hex socket set screws that press with a ball, a flattened ball that levels itself, or a head that does
not turn with the screw. Source: MISUMI FA catalog 2019 US, pp.1716 and 1717 (one spread). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

`<type><M>-<L>`, for example `RSM4-10.5`, `FSMB6-16` or `BALTAR6-30`.

| Types | Clamping end | M | L |
| --- | --- | --- | --- |
| `RSM`, `RSU` | ball | 3, 4, 5, 6, 8, 10, 12, 16 | the listed lengths, 5.2 to 53.3 |
| `FSM`, `FSU` | flattened ball | 4, 5, 6, 8, 10, 12, 16 (`FSU` to 12) | the listed lengths, 6 to 50 |
| `FSMB`, `FSUB` | flattened ball that cannot turn over | 6, 8, 10, 12, 16 | the listed lengths, 10 to 50 |
| `FSMG`, `FSUG` | the same with a serrated face | 6, 8, 10, 12, 16 | the listed lengths, 10 to 50 |
| `BALTAR`, `SALTAR` | loose head with a round end SR | 6, 8, 10 | 20 (`SALTAR` only), 30; 25, 40; 30, 50 |
| `BALTAN` | loose flat head | 6, 8, 10 | 30, 50; 40, 60; 50, 70 |

A code the page does not list is refused with the reason, in the same words from SolidCraft and from the checker, and with the type beside
it that does have that M and L. A code without its hyphen is answered with the code it stands for.

## What is modeled

The screw lies along the X axis, the hex socket opens at x = 0 and the clamping end points to +X. Each screw is two bodies: `Main`, the
threaded body, and `Ball` or `Head`, the part that presses.

- **Printed and checked:** L, the thread size M, the hex socket B and its depth (the shorter one in parentheses for the L marked with an
  asterisk), d1 and S of the ball, d2 and S1 or S2 of the flat, and for the long-lock screws l, l2, d or d1, SR, (F) and h.
- **Where L ends:** at the top of the ball, at the flat, or at the flat or tip of the head. On `FSMG` and `FSUG` it ends at the tooth roots:
  the teeth stand beyond L on the page, without a size, and are left out.
- **Approximate:** neck diameter, head length and neck length of the long-lock screws are scaled from the drawing.
- **Left out:** the thread's pitch and end chamfers, the drill cone of the socket, everything inside the body behind a flattened ball or a
  long-lock head, and the white polyacetal cap that comes with `BALTAN` (the diameter of its recess is not printed).
