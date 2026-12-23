# MISUMI roller chain sprockets 25B and 35B

`misumi.sp25b.sprocket` 0.1.0: SP25B, SSP25B, SP35B, BSP35B and SSP35B sprockets with a hub on one side. Source: MISUMI FA catalog 2019 US,
p.1512 (25B) and p.1513 (35B); the thread pitches come from p.2409. Every data row in `data/` cites its source. No MISUMI CAD or images are
included. Not made, endorsed or checked by MISUMI.

## Codes

`<type><teeth>-<S or N>-<bore>`, for example `SP25B16-N-10` or `SSP35B17-S-11`.

| Type | Material | Teeth | Codes |
| --- | --- | --- | --- |
| `SP25B` | 1045 carbon steel or equivalent | 16-26, 28, 30, 32, 34-36, 38, 40 | 73 |
| `SSP25B` | 304 stainless steel equivalent | 16-26, 28, 30, 32 | 39 |
| `SP35B` | 1045 carbon steel or equivalent, induction hardened teeth tip | 9-26, 28, 30, 32, 34-36, 38, 40 | 259 |
| `BSP35B` | 1045 carbon steel or equivalent, induction hardened teeth tip, black oxide | 9-26, 28, 30, 32, 34-36, 38, 40 | 233 |
| `SSP35B` | 304 stainless steel equivalent | 10-18, 20-24, 30, 32, 40 | 95 |

S is the plain pilot bore, one size per number of teeth. N is the finished bore with a New JIS keyway and two tapped holes. `10K` is the
10 mm bore with the 4 x 1.8 mm keyway and M5 instead of 3 x 1.4 mm and M4.

`codes.txt` builds every size once and every printed bore of both series.

## The model

The axis is X. The toothed plate runs from x = 0 to 2.8 (25B) or 4.3 mm (35B) and the hub lies toward +X, up to x = L. The keyway, a tooth and the
first tapped hole are on +Y.

- **Printed and checked:** number of teeth, Dp, Do, H, L, script l, the plate width, bore D, keyway b2 x t2, thread size, the 120 degrees between the
  tapped holes (not their side), and the hub groove 4.4 x GD of the 35B sprockets with 9 to 13 teeth.
- **M6 instead of M8** for 17 teeth with the 25 mm bore, as the note on p.1513 says.
- **Appearance only:** the tooth form. The page prints none. Each gap is a roller seat on Dp with the printed roller diameter of the chain, and two
  straight flanks at a chosen angle of 30 degrees.
- **Not held by the page:** a tooth tip is drawn on the keyway; the page allows 0.5 mm between them. The side of the second tapped hole is not settled by the
  page; it is drawn clockwise from the keyway, seen from the hub end, and not checked.
- **Not modeled:** the taper of the tooth tips, the rounded hub edge, tolerances and the set screws. The bore of the tapped holes is not printed: it is drawn at the
  tap drill (M4 3.3, M5 4.2, M6 5.0, M8 6.8), except M6 with a 5 mm keyway (4.8), where the 5.0 drill would just touch the keyway walls.

## A misprint on the page

- `SP35B9` prints Dp 27.5, `BSP35B9`, whose other sizes are the same, 27.85. The pitch 9.525 mm gives 27.85, as every other row does.
  `SP35B9` is made with Dp 27.85 and its description says so.

## Refused

- The pilot bore S for BSP35B, which the page does not offer.
- Any number of teeth or bore that the page does not print for the type; the refusal names the printed ones.

The chains on the same pages are not part of this generator.
