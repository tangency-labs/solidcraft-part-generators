# MISUMI plastic rollers with bearings, straight and double flanged

`misumi.rorpos.plastic-roller` 0.1.0: rollers milled from plastic with a press-fit ball bearing in each end, straight or with a flange at both ends. Source: MISUMI FA catalog 2019 US, p.1152
(types, drawings, sizes) and p.1153 (examples). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

- Straight: `<type><No.>-L<L>`, for example `RORPOS60-L75`: outer diameter 60, length 75 mm. The No. can name a second bearing: `RORPOS30-10-L30` has a bore of 10 in place of 8.
- Double flanged: `<type><No.>-D<D>-L<L>-E<E>-G<G>`, for example `RORPOWF80-D60-L90-E10-G10`: flanges of 80 mm, 60 mm between them over a length of 90 mm, flanges 10 and 10 mm wide.

| Straight | Double flanged | Plastic | Bearings |
| --- | --- | --- | --- |
| `RORPOS` | `RORPOWF` | polyacetal | steel |
| `RORPHS` | `RORPHWF` | polyacetal | stainless steel |
| `RORPES` | `RORPEWF` | UHMWPE | steel |
| `RORPJS` | `RORPJWF` | UHMWPE | stainless steel |
| `RORPSS` | none | polypropylene | steel |
| `RORPQS` | none | polypropylene | stainless steel |
| `RORMCS` | `RORMCWF` | MC nylon | steel |

D, L, E and G go in 1 mm steps within the printed ranges. A code that is not in the catalog is refused with the reason and the printed range, in the same words from SolidCraft and from the checker.
When only the letters are missing, the refusal names the code with them.

## What is modeled

Three bodies along the X axis: the plastic roller and a bearing in each end. One end face is at x = 0; a flanged roller has the flange E there and the flange G at the other end.

- **Printed and checked:** D and L; F, E and G and which end each flange is on; the hole dh; the seats D1 of depth B; both bearings d x D1 x B and their places.
- **Simplified:** a bearing is one plain ring.
- **Not checked:** the press fit and the material. The page prints no tolerance for these types.

The press-fit plastic rollers of the same page (`ROASP`, `ROAAP`, `RORASP`, `RORAAP`) are not in this generator.
