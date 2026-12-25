# MISUMI precision pivot pins, straight, retaining ring

L selectable: CDG, CDGH, SCDG, D 3 to 12. L configurable in 0.1 mm steps: CCG, CCGH, PCCG, PCCGH, GCCG, SCCG, SCCGH, GSCCGH,
D 2 to 25. From the 2019 US catalog, p.939 (corrected edition of the page).

Codes: `<type><D>-<L>`, and for the configurable types `<type><D>-<L>[-NC<N>]`.
Examples: `CDG8-30`, `CCG15-120.3`, `CCG15-120.3-NC3`.

## What is drawn

x = 0 is one end face and the pin runs to +X. Both ends are the same.
Each groove (d, m) lies inside N: its inner wall is N from the end face, or NC when the code has it. L is the length between the two inner
walls, so the pin is L + 2N long.

- Printed and checked: D, L, N or NC, d, m and the overall length.
- **Left out:** the end chamfers, printed as C0.5 or less without a size; the identification grooves; the retaining rings.
- Refused: NC on the types with selectable L; every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
