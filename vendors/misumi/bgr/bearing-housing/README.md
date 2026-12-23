# MISUMI bearings with housings: standard with pilot, retained

`misumi.bgr.bearing-housing` 0.1.0. Source: MISUMI FA catalog 2019 US, pp.966-967; every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `BGRRB`, `BGRR`, `BARR`, `SBARR`, `SBGRR` (round) | `<type><bearing><seal>[-NA]` | `BGRR6000ZZ` |
| `BGSRB`, `BGSR`, `BASR`, `SBASR`, `SBGSR` (square) | `<type><bearing><seal>[-NA]` | `BGSR608VV` |
| `BGCRB`, `BGCR`, `BACR`, `SBACR`, `SBGCR` (compact) | `<type><bearing><seal>[-NA]` | `BGCR6903DD-NA` |

The bearings are 623 to 6210 (square up to 6208; `BA..` up to 6204; `S...` 606 to 6204). Seals ZZ, VV and DD: VV not for 623, 624,
605 and 606; 6010 and 6210 are ZZ only, because the size table prints only ZZ for them although the Available Types table lists all
three. NA ships the bearing and the retaining ring not assembled.

A code the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker, with the code
that is offered when there is a near one.

## What is modeled

The shaft axis is X. x = 0 is the end of the pilot; x = T is the counterbore face, where the retaining ring sits. The distance A lies
along Z, the flats W face -Y and +Y.

- **Printed and checked:** pilot D1 and S, dh bore and l1, D bore, outline, mounting holes with counterbores and thread size, the
  bearing sizes, the start of the retaining ring groove at l1 + B. The diameter d2 of the tapped holes (the tap drill) is modeled but never checked.
- **Scaled from the drawing:** the retaining ring and its groove.
- **Approximate:** the inside of the bearing (a plain body), the opening of the ring, the place of the loose parts with NA.
- **Not modeled:** tolerances, surface roughness, materials and the R0.3 or less at the foot of the pilot (left sharp).
