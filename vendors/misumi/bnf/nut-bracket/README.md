# MISUMI ball screw nut brackets, block type (BNFB, BNFM, BNFR, BNFA)

The block that carries a ball screw nut under a table: a bore with a slot open downward, the nut flange screwed to one end face, four threaded
holes in the mounting face. Source: MISUMI FA catalog 2019 US, p.810 (the later edition of the page file, `_001`).

## Ordering codes

`<type><No.>-<H>`, for example `BNFB802S-20`. H is the height from the mounting face to the bore axis, one of the numbers the page prints for
that No. The page's part number example prints no H (`BNFB802S`). The `-<H>` suffix is our form, not one printed on the page: it follows how other
MISUMI part numbers write a selected value.

| Type | Material | Surface |
| --- | --- | --- |
| `BNFB` | 1045 carbon steel equivalent | black oxide |
| `BNFM` | 1045 carbon steel equivalent | electroless nickel plating |
| `BNFR` | 1045 carbon steel equivalent | low temperature black chrome plating |
| `BNFA` | 5052 aluminum alloy | clear anodize |

42 sizes, No. 801X to 3210R. Refused: a missing or unlisted H, any other No., No. 2505C (the page prints no L and no l3 for it) and the motor
joint units BJS and BJSM of the facing page. `codes.txt` builds every size with its smallest and largest H.

## What is modeled

The bore lies along X. Datum face A, the end with the nut holes, is at x = -L/2; the mounting face at z = +H; the slot opens toward -z.

- **Printed and checked:** A, H, B, P.C.D., K, M1 x ell (four holes, two on No. 802R), D, l1, F, L, l2, l3 and M2 x ell.
- **As printed, mind the wall:** on No. 2505R, 2510S, 2510R, 3232R and 3210R the second M2 row is 5 mm from the face opposite datum
  face A, so the M10 thread reaches that face with no wall left.
- **Appearance, approximate:** threads are cosmetic on an ISO coarse tap drill that ends flat at ell; no edge chamfers or countersinks.
