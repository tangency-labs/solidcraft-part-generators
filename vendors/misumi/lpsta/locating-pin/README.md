# MISUMI straight locating pins, tapered or spherical tip

`misumi.lpsta.locating-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1612 (tapered tip) and p.1613 (spherical tip). Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `LPSTAM6-L14.0-E2.5-A30` | LPSTA; tapped back end LPSTTA | D 1, 2, 3, 4, 5, 6, 8, 10; tapped 5, 6, 8, 10 |
| `LPSTAM6-L14.0-E0.5-A30-MH` | the same, with the MH tap in the tip | D 6, 8, 10 |
| `LPSQAM6-L14.0` | LPSQA; tapped back end LPSQTA | the same D |

Each type also with G, B, S, H or C in front (material and plating). The letter behind the type is the tolerance of D: M m6, P p6, G g6, H h7.
L and E go in 0.1 mm steps, E 0.5 to 10.0; A is 15, 30, 45 or 60. The page keeps the tip at 0.73 mm or more (with MH: the thread + 2 mm),
so the longest E depends on D and A; a refusal names it.

Printed but refused, because they are not modeled: the alterations GDC, AC, DKM, DKP, DKG and DKH. The page's second example,
`BLPSTTAG8-L29.3-38.3-A15`, has no E and is a misprint; it is refused too.
Its example `LPSTAP6-L18.5-E4.0-A45-AC` is refused for its E: 4.0 leaves no tip of 0.73 mm on D 6 at 45 degrees, by the page's own limit. `codes.txt` has it with E1.0.

## What is modeled

The pin lies along X as the pages draw it: the back end at x = 0, the tip toward +X. L does not include the tip.

- **Printed and checked:** D, L, E, A, the spherical tip (SR D/2), the chamfer C on the back end, each thread with its size, depth and end.
- **Chosen:** the tap drill under a thread, and its flat end at the printed thread depth.
- **Not modeled:** the center holes and the identification groove of the 440C types, drawn without a size.
- **Not checked:** tolerances (D by its letter, L +0.3/0), roughness, material, surface treatment and hardness.
