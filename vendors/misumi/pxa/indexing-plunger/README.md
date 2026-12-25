# MISUMI indexing plungers with knob

`misumi.pxa.indexing-plunger` 0.1.0: spring-loaded locking pins that are pulled back with a knob, with fine or coarse thread, with a flange,
with a tapped nose, and in short, compact and long bodies. Source: MISUMI FA catalog 2019 US, p.1764 to p.1767. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Part | Sizes |
| --- | --- | --- |
| `PXA`, `PXK`, `PXYA`, `PXYK`, `SXPA`, `SXPK`, `SXYK` | fine thread | `10`, `12`, `16` |
| `PMXA`, `PMXK`, `PMXYA`, `PMXYK` | coarse thread | `6M`, `8M`, `10M`, `12M` |
| `FPXA`, `FPXK`, `FPXY`, `FPXR` | with flange | `8`, `8L`, `10`, `10L`, `12`, `12L`, `16`, `16L` |
| `PXTAB`, `PXTAS`, `PXTNB`, `PXTNS`, `PXTYB`, `PXTYS`, `PXTSB`, `PXTSS` | with tapped nose | `10-5`, `10-8`, `12-6`, `12-10`, `16-7`, `16-12` |
| `PXSAN`, `PXSAS`, `PXSKN`, `PXSKS`, `PXRAN`, `PXRAS`, `PXRKN`, `PXRKS` | short, aluminum knob | `12`, `16` |
| `PXSA`, `PXSK`, `PXRA`, `PXRK` | short, plastic knob | `12`, `16` |
| `PMXSB`, `PMXSM`, `PMXYSB`, `PMXYSM` | compact | `8`, `10` |
| `PXAL`, `PXKL`, `SXPAL`, `SXPKL` | long | `8`, `8L`, `10`, `10L`, `12`, `12L`, `16`, `16L` |

That is 181 codes, for example `PXK16`, `PMXA6M`, `FPXR12L` and `PXTNS16-12`. The number is the thread size M; the second number of the PXT
types is the stroke S. Which types have a lock nut and which hold the pin back (rest position) is in `data/types.csv`. Any other size is refused
with the printed list, in the same words from SolidCraft and from the checker, and with the right code where there is a near one: `PMXA6` is
answered with `PMXA6M`, `PXTAB10` with `PXTAB10-5` and `PXTAB10-8`. `SXYA` is refused: the page prints a dash in its place.

## What is modeled

The part lies along X with the pin fully out: the pin tip is at x = 0, the body follows on +X and the knob ends at x = L. The lock nut and the
flange are bodies of their own. Two flats of each hexagon face +Z and -Z; the long side W of the flange lies along Y.

- **Printed and checked:** L, S, L1, L2 (L5 on `PMXYA` and `PMXYK`), L3, L4, D, D1, SW1, SW2, B, M, M1, the round pin end, and W, A, P, d, C4 and
  thickness of the flange.
- **Rest position types** have their own length L where the table prints one. Only the length changes: the notch and tongue are drawn without
  sizes and are not modeled.
- **S of the fine and coarse types** is headed as the minimum stroke.
- **Flange and lock nut:** on `FPXK` and `FPXR` the flange sits on the face of the nut toward the knob, so the nut is on the pin side, as drawn.
- **Pin diameter:** where the printed limits leave out B, the pin is drawn at their middle: B - 0.05 mm on the fine types, B - 0.03 mm on the
  flanged, tapped, short and long types. The coarse and compact types are drawn at B.
- **The corners of the flange** are cut 4 mm as printed (4-C4). The drawing shows them smaller.
- **Scaled from the drawing, never checked:** rim height and stem of the knob, the neck, the threaded length of the short and compact types, the
  depth of the M1 hole, and the places of the lock nut and the flange.
- **Chosen:** the tap drill under the M1 thread, which the page does not print.
- **Not modeled:** the spring and the inside of the body, the flare, dome and knurl of the knob, the end of the pin where it is drawn without a
  size, chamfers, and the threads in the lock nut and the flange.
- **Mass** is left out: on p.1764 `PMXYK10M`, with lock nut, is printed lighter than `PMXYA10M` without, and on p.1766 the type names above the
  masses of the aluminum knob types are repeated.

The full list is `not_guaranteed` in `generator.toml`.

## Other generators

The spring plungers and micro spring pins of p.1760 and p.1761 are made by `misumi.pjl.spring-plunger`.
