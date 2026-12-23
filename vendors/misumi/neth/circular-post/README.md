# MISUMI circular posts

`misumi.neth.circular-post` 0.1.0: the circular posts with configurable thread length and diameter of pp.2220 and 2221. Source: MISUMI FA
catalog 2019 US (drawings, type table, size tables, notes). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>-F<F>[-G<G>][-SC<SC>]-M<M>-N<N>`, for example `ETKH15-210.5-F40-M6-N8` or `NETPS12-300-F40-G20-SC150-M8-N8`.

| Types (add `S` for wrench flats) | Right end | Page |
| --- | --- | --- |
| `NETH`, `ETKH`, `PETH`, `SETH` | tapped hole N | 2220 |
| `NETL`, `ETKL`, `PETL`, `SETL` | stud N, N x 1.5 long | 2220 |
| `PETP`, `SETP`, and only with flats `NETPS`, `ETKPS` | stud N, G long | 2221 |

`N` types are 1018 carbon steel, `ETK` black oxide, `PET` electroless nickel plated, `SET` 304 stainless steel. D is 5 to 50; D 35, 40
and 50 are offered only for the five-letter types starting with N, E or P (NETHS, ETKHS, PETHS,
NETLS, ETKLS, PETLS, NETPS, ETKPS, PETPS), as the note under each table says.

Refused with the reason, in the same words from SolidCraft and the checker: a value outside its printed range or step, a thread not
listed for the D, `L < N x 3 + 2` and `W - N < 2` with `L - SC <= N x 3` (p.2220 types, as printed under that table), `SC > L - l1`,
a missing or extra `G` or `SC`, `NETP` and `ETKP` (not offered without flats), and the alterations FC, HL, LKC, ND and MD.

## What is modeled

A post along the X axis, as the side view is printed. x = 0 is the left body face: the M stud runs to x = -F, the body to x = L.

- **Printed and checked:** D (nominal), L (the body only), F, M, the plain length A, R0.5 at the root of the M stud, the N x 2 tapped
  thread, the N stud of N x 1.5 or G, the wrench flats across W, SC from the left face and l1 long, facing front and back.
- **Approximate:** the depth of the drill bore under the tapped thread and its point (scaled from the drawing, `data/tap.csv`), the tap
  drill itself. Threads are cosmetic; M2.6 has no thread feature.
- **Left out:** the relief neck at the root of the N stud and every end chamfer (drawn without a size).
- **Not checked:** tolerances, surface roughness, material, hardness and finish.

The page warns that with `F >= M x 5` the thread may be less precise; such codes are accepted.
