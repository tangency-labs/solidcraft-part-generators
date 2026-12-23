# MISUMI compact and double flanged linear bushings

`misumi.lhrk.flanged-bushing` 0.1.0: the compact single flanged bushings (p.380) and the standard double flanged bushings, with
those counterbored from the other side (p.381). Source: MISUMI FA catalog 2019 US; the black chrome sizes are on p.374.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

The single standard flanged types `LHFR` and `LHFS` of p.379 and the straight types are in `misumi.lb.linear-bushing`.

## Codes

`<type><dr>`, then at most one grease letter `L`, `G` or `H`: `LHCK16`, `LHFSW12L`, `LHFRW-N20`. (p.380 prints its own list of
examples one line off; pp.374 and 381 print L, G and H against L, G and H.)

| Types | Round, square, compact flange | dr |
| --- | --- | --- |
| Compact single, plain and nickel plated | `LHRK`, `LHSK`, `LHCK`, each also with `M` | 6, 8, 10, 12, 16 |
| Double, counterbored from the flange face | `LHFRW`, `LHFSW`, `LHFCW`, each also with `-N`, `F`, `M`, `MF`; `SLHF?W`, `SLHF?WS` | 3 to 50 (15 sizes) |
| Double, black chrome | `LHFRWR`, `LHFSWR`, `LHFCWR` | 6 to 30 (p.374) |
| Double, counterbored from the other side | `LHZRW`, `LHZSW`, `LHZCW` | 3 to 50 |

p.381 also prints that dr 3 and 4 come without a seal, as the `-N` types do. Seals are not modeled and no property names one.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

The bushing lies along X: the free end face of the flange at x = 0, the sleeve toward +X, L long overall. The bore is a plain
cylinder of diameter dr, the sleeve has diameter D and the flange diameter H and thickness T. A square flange has flats W apart,
a compact flange flats D+6 apart; the holes of a compact flange lie on its long axis.

| Types | Flange end | Holes | Counterbores open to |
| --- | --- | --- | --- |
| `LHRK` | round | 4 on P.C.D. | the free end face; each runs out to the rim as a slot d1 wide with a round end of radius r |
| `LHSK` | square | 4 on P.C.D., toward the corners | the free end face; each takes the whole corner beyond the line through the hole, plus a half circle of radius r |
| `LHCK` dr 6 to 12 | compact | 2, A apart | the free end face; slots out to the rim |
| `LHCK` dr 16 | compact | 4, F by A | the free end face; each corner beyond the hole is open to the rim and to the flat, inner corner radius r |
| `LHF?W` | all three | 4 on P.C.D.; compact dr 3 to 13: 2, A apart; compact dr 16 to 50: 4, F by A | the free end face, round counterbores d1, depth t |
| `LHZ?W` | all three | as `LHF?W` | the flange face toward the body |

Not modeled: balls, retainer, seals and their seats, the rounds on the flange and sleeve ends, the relief groove at the flange
root. Ratings, accuracy, material, plating and mass are never checked.
