# MISUMI locating pins for grippers

`misumi.ipma.gripper-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1634 (upper half). Every data row in `data/` cites it. Not made, endorsed
or checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `IPMA8-P13.0-L9.0-B1.5` | stepped: IPMA, SIPMA | D 5, 6, 8, 10, 12 (shank); P, L and B |
| `IPZA4-D17.0-L7.0` | counterbored: IPZA, SIPZA | No. 3, 4, 5; D and L |
| `IPTA4-D17.0-L7.0` | tapped: IPTA, SIPTA | M 3, 4, 5; D and L |

P, D, L and B go in 0.1 mm steps inside the range printed for the size and may be written without the decimal. Any other value is refused with
the printed list or range.

## What is modeled

The pin lies along X as the page draws it, its left end at x = 0.

- **Stepped:** the shank on the left with C0.5, the head on the right with C0.2 on its outer edge only.
- **Counterbored:** d1 goes through, the counterbore d2 opens to the right end, depth H. C1 on the left end, C0.2 on the right.
- **Tapped:** the thread opens to the left end, depth Mx2. C1 on the left end, C0.2 on the right.
- **Chosen:** the tap drill, and its flat end at the printed thread depth. A pin not longer than Mx2 is tapped through; the page says the tapped or
  pilot hole may go through when L is less than Mx4, and between the two it is drawn blind.
- **Not modeled:** the relief groove under the head and the center holes of the stepped pins, drawn without a size.
- **Not checked:** tolerances (shank m6, P and D g6, L), concentricity, roughness, material and surface treatment.
