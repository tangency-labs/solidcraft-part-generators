# MISUMI multi-layer slide plates

`misumi.grfz.slide-plate` 0.1.0: thin slide plates with a filled PTFE layer, in configurable sizes (GRFZ, GRFZ2H, GRFZ4H, GRFZ6H). Source: MISUMI FA
catalog 2019 US, p.736. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

- `GRFZ-<A>-<B>-<T>`, for example `GRFZ-150-50-1`: a plain plate, A 150 long, B 50 wide, T 1 thick.
- `GRFZ<n>H-<A>-<B>-<T>-X<X>-Y<Y>-<screw>`, for example `GRFZ2H-100-50-1-X80-Y25-N5`: with 2, 4 or 6 holes.

| Field | Values |
| --- | --- |
| A | 40 to 500 in 1 mm steps, B or more |
| B | 40 to 80 with T 1, 40 to 100 with T 2.5 |
| X | hole to hole along A: at least d + 5; 2H and 4H up to A - d - 5, 6H up to A/2 - d/2 - 2.5 |
| Y | 2H: lower edge to the holes, d/2 + 2.5 to B - d/2 - 2.5; 4H and 6H: row to row, d + 5 to B - d - 5 |
| screw | N3, N4, N5, N6, N8 (through holes 3.5, 4.5, 5.5, 6.5, 9 mm); P3 (countersunk, T 2.5 only, with d1 7.5 in the place of d in the rules) |

A code outside these limits is refused with the reason and the allowed range, in the same words from SolidCraft and the checker. A code that lacks
one hyphen is answered with the code it stands for.

## What is modeled

A flat plate as the front view shows it: A along X, B along Y, the countersinks in the top face.

- **Printed and checked:** A, B, T against its limits, X, Y, d, d1, h and the number of holes.
- **Drawn at the middle of the limits:** T - 0.08 mm, because the limits -0.13 to -0.03 leave out the nominal value.
- **Drawn without a number:** the holes are centered in A, the two rows of 4H and 6H in B.
- **Not modeled:** the layers of the material; the plate is one body.
- **Not checked:** the tolerances of A and B, surface roughness and material.
