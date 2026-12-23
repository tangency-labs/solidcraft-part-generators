# MISUMI shoulder bolts and low head shoulder screws

`misumi.gmsb.shoulder-screw` 0.1.0: screws with a ground shoulder between head and thread, 21 types. Source: MISUMI FA catalog 2019 US, pp.2414
and 2415. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example | Head | D | L | F and M |
| --- | --- | --- | --- | --- | --- | --- |
| `GMSB`, `SGMSB` (g6), `MSBH`, `SHMSB` (h7) | `<type><D>-<L>` | `GMSB10-50` | hex socket | 4, 5, 6, 8, 10 | listed, 10 to 60 | fixed by D |
| `GDMSB`, `GDSMSB` (g6), `HDMSB`, `HDSMSB` (h7) | `<type><D>-<L>-F<F>-M<M>` | `HDSMSB6.5-30-F12-M5` | hex socket | 4, 4.5, 5, 5.5, 6, 6.5, 8, 10 | 10 to 40, 50 or 60 in 0.1 steps | F in 0.5 steps, two or three M for each D |
| `LMSB`, `LSMSB` (e9), `LMSBG`, `LSMSBG` (g6), `LMSBH`, `LSMSBH` (h7) | `<type><D>-<L>` | `LSMSB6.5-30` | low, hex socket | as above | listed, 10 to 40 | fixed by D |
| `FMSB`, `FSMSB` (e9), `FMSBG`, `FSMSBG` (g6), `FMSBH`, `FSMSBH` (h7) | `<type><D>-<L>-<F>` | `FMSB4.5-30.5-4` | low, hex socket | as above | 10 to 40, 50 or 60 in 0.1 steps | F from M to 3 x M in 1 mm steps, M fixed by D |
| `MSBY` (e9) | `<type><D>-<L>` | `MSBY6-20` | knurled disk | 6, 8, 10 | 15, 20 (D6); 25 to 40 (D8, D10) | fixed by D |

An S in the type name (`SGMSB`, `SHMSB`, `GDSMSB`, `HDSMSB`, `LSMSB`, `FSMSB` and their G and H types) is stainless steel.

L is the shoulder only, from the head to the step before the thread. A code the catalog does not offer is refused with the reason, and with the
nearest offered code where there is one: a D or L that is not listed, lengths printed in parentheses (GMSB only) or without the asterisk (not in
g6 and h7), MSBH in D4 and SHMSB in D10, an M the size does not have, a wrong step, and L + F above the printed limit.

## What is modeled

The axis is X. x = 0 is the seat, the face of the head that looks at the thread. The head is E thick toward -X, the shoulder L long and the thread
F long toward +X. On MSBY, E includes the 2 mm collar of diameter D + 4.

- **Printed and checked:** D, L, E, F, A, the hex socket B x C, M, the MSBY collar, and that the seat is flat from T outward.
- **M = D** (GDMSB types): no step between shoulder and thread, as drawn; the thread is F long.
- **Nominal D:** the g6, h7 and e9 limits are stated in the part and not drawn.
- **Left out, because the page prints no size:** the undercuts under the head and before the thread, the chamfers of the head and of both ends of
  the thread, the drill point of the socket, the thread run-out of M = D, the knurl of MSBY, and the identification grooves and marks (p.2415 prints
  mark 1 for g6, 2 for h7 and 0 for e9, and does not say whether the number is stamped or counted in dots).

F of the FMSB types in D4 (M2.5) is read as whole millimeters, 3 to 7: the page prints "M<=F<=Mx3" and "1 mm Increment".

## Other generators

Fulcrum pins (`CBD`, `CBDR` and their types), short shoulder screws with other heads, are made by `misumi.cbd.fulcrum-pin`.
