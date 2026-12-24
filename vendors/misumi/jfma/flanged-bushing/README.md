# MISUMI flanged oil-free bushings, resin bushing in an aluminum housing

`misumi.jfma.flanged-bushing` 0.1.0: plain bushings to bolt on, with a round or a compact flange. Source: MISUMI FA catalog 2019 US, p.465. Every
data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>`, for example `JFRA10`: compact flange, for a 10 mm shaft.

| Type | Flange | d |
| --- | --- | --- |
| `JFMA` | round, four holes on P.C.D. | 6, 8, 10, 12, 16 |
| `JFRA` | compact, two holes (d 6 to 12) or four (d 16) | 6, 8, 10, 12, 16 |

Any other size is refused with the printed list, in the same words from SolidCraft and from the checker.

## What is modeled

The bushing lies along the X axis: the free face of the flange at x = 0, the sleeve toward +X, L long overall. The counterbores open to the free
face. The flats of the compact flange lie across Y, its holes along Z.

- **Drawn at nominal size:** D, L, L1, H, T, d1, d2, t and the hole positions.
- **Drawn at the middle of the printed limits:** the bore d, and the sleeve beyond L1, 0.2 mm smaller than D.
- **One body:** housing, resin bushing (S long) and both seals, with one plain bore.
- **Left out:** the wider housing opening at both ends, the seats of the seals, the narrow groove at the flange and the rounds at the far end, all without printed sizes.
- **Not checked:** material, surface treatment.

## Other generators

The resin bushings alone are in `misumi.jzb.resin-bushing`, height adjusting spacers for the flange in `misumi.lcsr.flange-spacer`.
