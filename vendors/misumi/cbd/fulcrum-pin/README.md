# MISUMI fulcrum pins (shoulder screws)

CBBD, CBBDH, CBD, CBDG (slot head), CBDBR, CBDBRH, CBDR, CBDGBR, CBDGR (hex socket), CBDBW, CBDBWH, CBDW (wrench flats), CBDBL, CBDL
(hex head), and the configurable FCB.. types of the same names except FCBDG, from the 2019 US catalog, pp.954-955.

Code: `<type><D>-<L>` for the standard types; `<type><D>-<L>-A<A>-E<E>-F<F>`, then `-PC` when wanted, for the configurable ones (the hex
head types take no A). Examples: `CBD6-10`, `FCBDBR6-10.0-A10-E2.5-F6-PC`.

## What is drawn

x = 0 is the seat, the face of the head the shoulder stands on. The head is E thick toward -X; the shoulder of diameter D is L long; the
thread is F long from the shoulder end face.

- Printed and checked: D, L, E, F, A, the chamfer C, the slot W x h, the socket B x h1, W1, G, the thread size M, the thread run-out, and
  the PC relief g x f.
- **Not modeled:** the chamfer at the thread tip, the drill point under the socket, the chamfer of the hex head. None of them has a printed
  size. M2.6 (D4) is printed, but it is not an ISO 261 size and SolidCraft has no thread of it: no thread feature.
- Nominal D; the printed limits (-0.01/-0.05, g6 for the precision types) are stated only.

## Refused

- Sizes a table does not list, with the configurable code where that makes the same pin.
- FCBDG: the configurable table has no precision slot type. D13 and D15 have no slot type, D13 no precision socket type.
- FCBDBR, FCBDBRH and FCBDR with E + L under 2 x h1 + 2, the printed condition. It does not name the precision types FCBDGBR and FCBDGR.
