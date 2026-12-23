# MISUMI bearing lock nuts, square and hexagon

`misumi.bng.bearing-nut` 0.1.0: the nuts that hold a bearing's inner ring on a threaded shaft end and are locked by a set screw. Source: MISUMI FA
catalog 2019 US, p.1063. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>`, for example `BNR12`: a square nut with the fine thread M12 x 1.0.

| Types | Shape | Thread | Material | Sizes M |
| --- | --- | --- | --- | --- |
| `BNG`, `BNGC`, `BNGS` | square | coarse | 1018 steel, 1045 steel (22-28 HRC), 304 stainless steel | 3 4 5 6 8 10 12 16 20 24 30 |
| `BNR`, `BNRC`, `BNRS` | square | fine | as above | 3 4 5 6 8 10 12 15 17 20 25 30 35 40 50 |
| `BNCM`, `BNCMS` | hexagon | coarse | 1018 steel, 303 stainless steel | 5 6 8 10 12 16 20 24 30 |
| `BNSC`, `BNSCC`, `BNSCS` | hexagon | fine | 1018 steel, 1045 steel (20-24 HRC), 303 stainless steel | 5 6 8 10 12 15 20 25 30; `BNSCC` from 6 |

That is 122 codes. The 1018 and 1045 steel nuts have a black oxide finish.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker. When the size exists with the
other thread, the refusal names that code: `BNG15` is answered with `BNR15` and `BNSC16` with `BNCM16`. `BNSCC` has no
coarse type, so its refusals name the printed sizes.

## What is modeled

One body along the X axis, the plain back face at x = 0 and the collar end face at x = B. The first set-screw hole points to +Z.

- **Printed and checked, square nut:** B, F, the round D over the corners, the collar d and its height S, the thread size M, and the set-screw hole: its
  size m, its distance C from the collar end face, and its place in a rounded corner.
- **Printed and checked, hexagon nut:** B, F, the hexagon thickness b, the collar D (d 0/-0.2 in the drawing), its chamfer C, the thread size M, and
  two set-screw holes M1 at b/2 from the back face, each in a flat.
- **Measured from the drawing, not a printed dimension:** the 120 degrees between the two set-screw holes of the hexagon nut.
- **Threads:** plain holes at the major diameter, like the other MISUMI nuts here. So `BNG12` and `BNR12` have the same shape, and so do `BNCM12` and `BNSC12`. The printed
  threads, `M12 x 1.75` and `M12 x 1.0`, are not stored on the part: the ordering code identifies them.
- **Approximate:** the start of the set-screw holes inside the bore. It leaves nothing behind, except in the M3 nuts: two slivers at most 0.03 mm thick.

## Left out

- The set screw and the copper alloy set piece that come with the nut.
- The bevel of the bore edge at the collar end of the square nut and the identification mark (C) of BNGC and BNRC: no size is printed.
- The round identification groove in front of `BNSCC`: the page only mentions it, without a drawing or a size.
- The hexagonal clamping screw nuts of the page (`BNBM`, `BNBMS`, `BNBS`, `BNBSC`, `BNBSS`). They are refused as not modeled.
