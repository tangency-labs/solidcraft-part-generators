# MISUMI precision pivot pins, cotter pin

L selectable: CMG, CMGH, SCMG, D 3 to 12. L configurable in 0.1 mm steps: CLGN, CLGHN, PCLGN, PCLGHN, GCLGN, SCLGN, SCLGHN,
D 3 to 25. From the 2019 US catalog, p.938 (corrected edition of the page).

Codes: `<type><D>-<L>`, and for the configurable types `<type><D>-<L>[-NC<N>]`.
Examples: `CMG8-30`, `CLGN15-120.3`, `CLGN15-120.3-NC3`.

## What is drawn

x = 0 is one end face and the pin runs to +X. Both ends are the same.
The two holes d run through along Z. Their axes are N from the end faces, or NC when the code has it, and L is what is left between their
near walls, so the pin is L + 2N + d long.

- Printed and checked: D, L, N or NC, d and the overall length.
- **Left out:** the end chamfers, printed as C0.5 or less without a size; the identification grooves; the cotter pins.
- Refused: CMG3-16 and CMG4-18, which the page marks as not available; NC on the types with selectable L; every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
