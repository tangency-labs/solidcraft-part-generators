# MISUMI cover screws

`misumi.cbbt.cover-screw` 0.1.0: screws whose shank is thinner than the thread between the head and the threaded end, so that they stay
in a cover (captive screws). Source: MISUMI FA catalog 2019 US, p.2400 and p.2401, in the newest edition of that file. Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>-<thread length>-<L>`, for example `GUTBG5-3-16`: M5, thread length 3 mm, L 16 mm. `CBBT` has one thread length per size, which is
not in its code: `CBBT5-20`.

| Type | Head | Material | Lengths | Codes |
| --- | --- | --- | --- | --- |
| `CBBT` | button head | 304 stainless steel or equivalent | L from a list | 21 |
| `FCBBS` | button head | 304 stainless steel or equivalent | 1 mm steps | 2,117 |
| `FGUTM` | hexagon socket head | 4137 alloy steel, electroless nickel plating | 1 mm steps | 1,626 |
| `FGUTS` | hexagon socket head | 304 stainless steel or equivalent | 1 mm steps | 1,626 |
| `FRNCS` | knurled, with a collar | 303 stainless steel or equivalent | 1 mm steps | 767 |
| `GUTBG` | extra low head | 304 stainless steel | L from a list | 38 |
| `GUTBT` | low head | 304 stainless steel | L from a list | 35 |

That is 6,230 codes, each type in M3, M4, M5, M6 and M8. `codes.txt` builds every size of every head; for `CBBT`, `GUTBG` and `GUTBT` every
thread length with its shortest and longest L.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker, with the printed list or
range and the right code when there is a near one: two lengths in the wrong order, an L listed with another thread length of the same size, a
`CBBT` with a thread length, a code without its thread length or without a hyphen.

## What is modeled

- The screw lies along X: seat at x = 0, tip at x = L, head on the negative side. **L never includes the head.** For `FRNCS` it starts at the
  face of the 2 mm collar, not at the knurled head.
- **The thread is at the tip.** The shank d lies between the head and the thread and is L less the thread length long. The types with
  configurable lengths may be threaded up to the head (thread length equal to L); they then have no thinner shank.
- **Printed and checked:** head diameter A, head height E, width across flats B, thread size M, both lengths and the end the thread lies at,
  d inside its limits 0/-0.3 mm, the round r 0.3 between the seat and the shank, the collar of `FRNCS`.
- **Socket depth.** `CBBT` and `FCBBS`: the printed minimum C, to the flat floor of the hexagon. `GUTBT`: the printed maximum t, to the flat
  floor. `GUTBG`: the printed maximum t ends at the tip of the cone below the hexagon, so the flat floor is scaled from the drawing (1.5 mm for
  M3, 1.8 mm for the others). `FGUTM` and `FGUTS`: no depth is printed; it is scaled from the drawing (1.7, 2.3, 2.9, 3.5 and 4.7 mm).
- **Approximate:** the button head's flat top (scaled from the drawing) and its curve.
- **Not modeled:** the thread helix, the chamfer at the tip, the cone under the hexagon, the knurl, the chamfer on the head of `FGUTM` and
  `FGUTS`. No washer or ring is printed as supplied.

A `GUTBG` socket reaches below the 1.3 or 1.5 mm head into the shank. That is how the catalog draws it.

## Editions of the page

The first edition of the file prints the thread length of `FRNCS` M3 and M4 as 5 to 16 mm, the newest one as 4 to 16 mm. The newest is used.
