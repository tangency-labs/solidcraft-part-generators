# MISUMI nuts (2019 US p.2430 and p.2431)

## Ordering codes

| Code | Nut | Design |
| --- | --- | --- |
| `SNTRC<M>`, `SNTRCS<M>` (thin), `PACK-` forms | compact hex nut, M4 to M12 | hex-nut |
| `FNT<M>` | domed, M3 to M24 | acorn-nut |
| `NT<M>`, `SNT<M>`; `NTFL<M>-<L>`, `NTFLS<M>-<L>` | tall, fixed or configurable length | tall-nut |
| `FRNT<M>-<D>-<T>`, `FRNTS...` | knurled, M3 to M10 | knurled-nut |
| `FRNUT<M>`, `FRSNUT<M>` | flanged, M3 to M10 | flange-nut |
| `RBNT<M>` | cylindrical with a cross thread, M3 to M12 | cylindrical-nut |
| `RNSB<M>`, `RNSM<M>`, `RNLB<M>`, `RNLM<M>` | round with a hex socket, M4 to M10 | socket-nut |
| `CRNT<M>`, `CRNTS<M>` (fine), `SCRNT<M>`, `SCRNTS<M>` | round with side holes, M10 to M30 | side-hole-nut |

## What is modeled

Threads are cosmetic on a tap drill bore. The flange is at z = 0, the hex socket is at z = 0 with the thread from the far end, the dome
points to +Z, and the slot of the cylindrical nut is at x = 0. Knurls and unprinted chamfers are left out; `generator.toml` lists
everything that is not guaranteed.
