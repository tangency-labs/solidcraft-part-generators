# MISUMI shafts for tension, push type and pull type

NSFMRPS, SFMRPS, PSFMRPS, SSFMRPS (push) and NSFMRPL, SFMRPL, PSFMRPL, SSFMRPL (pull), D 6 to 35,
from the 2019 US catalog, p.896 (corrected edition of the page).

Codes: `<type><D>-<L>-F<F>` for push, `<type><D>-<L>-F<F>-T<T>` for pull.
Examples: `SFMRPS20-250-F30`, `SFMRPL12-300-F15-T7`. L, F and T take 0.1 mm steps.

## What is drawn

x = 0 is one end face. Each end has two parallel flats, W apart and F long; the shaft is round over L between them, so it is L + 2F long.
The end faces have C0.5 all round, along the flats too, as the side view draws it.
The pull type has one tapped hole M through each end, T from the end face. Its axis runs parallel to the flats, through the shaft axis:
the side view that shows the flats edge on shows the holes as circles, and the end view shows them dashed from one round side to the other.

- Printed and checked: D, W, L, F, T, C0.5, the thread size, the direction of the holes.
- **Appearance only:** the tap drill bores. Threads are cosmetic; M2.6 (D 6) is a plain bore without a thread feature.
- Refused: D 6 in stainless steel, L + 2F over the printed (Y), and the alterations FC, WFC, SC, TA and TB.

The page gives T and F their own ranges and no rule between them. A T longer than F is made as ordered: the hole then
runs through the round part.

See `not_guaranteed` in `generator.toml` for everything left out.
