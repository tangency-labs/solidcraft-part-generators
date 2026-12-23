# MISUMI hollow linear shafts, plain and one end tapped

`misumi.spj.hollow-shaft` 0.1.0. Source: MISUMI FA catalog 2019 US, p.276 (types, drawings, D tolerance, size table) and p.277 (part
number example, alterations). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>[-M<thread>][-SC<n>][-DKC][-LKC]`, for example `SPJ20-350`, `SPJT20-525-M16`, `SPTR30-730-M20-SC8`.

| Types | Shape |
| --- | --- |
| `SPJ`, `SSPJ`, `PSPJ`, `RSPJ` | hollow shaft |
| `SPJT`, `SSPJT`, `PSPJT`, `RSPJT` | one end tapped |
| `SPTR`, `SSPTR`, `PSPTR`, `RSPTR` | one end tapped, with wrench flats at SC from the tapped end |

No prefix: 52100 bearing steel equivalent. `S`: SUS440C stainless, only the sizes marked * (D 8 to 30), with its own d and longest L.
`P`: hard chrome plated. `R`: low temperature black chrome plated, D 30 or less and L 500 or less.

DKC (h5) and LKC (closer L tolerance, L in 0.1 mm steps) change tolerances only. DKC is refused on stainless and black chrome types.

## Refused

- `-MT1`, `-MT2`, `-MT3`: taper pipe taps. The page prints no tap depth for them (M x 2 has no M).
- `VC`, `WVC`, `WSC`, `RH`, `LH`: printed on p.277, not modeled.
- A tap whose M x 2 is longer than L, and anything the page does not offer. The message says why.

## What is modeled

A tube along the X axis; x = 0 is the tapped end (the page's M side).

- **Printed and checked:** L, D, d, the chamfer on the outer edges, the thread and its M x 2 length, SC, l1 and W.
- **Appearance, approximate:** the tap drill (nominal size less the coarse pitch, M x 2 deep, flat bottom). The page prints neither.
  On D20 with M16 the drill equals the bore d14, so there is no drilled step.
- **Largest printed value:** the chamfer "0.5 or less" or "1.0 or less" is drawn; the check asks only that it is not above that.
- **Volume:** checked only where no tap drill is drawn (plain shafts and D20 carbon steel with M16); otherwise a GAP, because it
  holds the drill.
- **Not checked:** tolerances, wall thickness deviation, surface roughness, material and surface treatment.

The page notes that tap pilot holes may go through when M x 2.5 + 4 >= L; that is not modeled.
Where M x 2 is the whole length (such as `SPJT40-60-M30`), the tap leaves no plain bore, and the check asks for exactly that.

No table-check map: the text reader of `tools/table-check` cannot read this page's joined text runs.
