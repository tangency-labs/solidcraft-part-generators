# MISUMI leveling bolts

`misumi.fjkb.leveling-bolt` 0.1.0: bolts that stand a machine on its spherical tip and are locked with a nut. Source: MISUMI FA catalog
2019 US, p.3181 (drawings, size tables, lengths); the page is the right half of `2019_US_3180.pdf`. Every data row in `data/` cites it.
Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>` for the types with a fixed length (`FJKB12`), `<type><M>-<L>` for the selectable ones (`FJKCF16-80`).

| Type | End you turn | M | L (mm) | Material |
| --- | --- | --- | --- | --- |
| `FJKB`, `FJKBS` | square | 12, 16, 20, 24 | 80, 98, 100, 112 | 1045 carbon steel; 304 stainless steel |
| `FJKBB` (fine thread) | square | 20, 24, 30 | 100, 112, 130 | 1045 carbon steel |
| `FJKBF` | square | 12, 16, 20 | 60/100, 80/100/120, 120 | 1045 carbon steel |
| `FJKC`, `FJKCS` | hexagon | 12, 16, 20 | 136 | 1045 carbon steel; 304 stainless steel |
| `FJKCF` | hexagon | 12, 16, 20 | 60/80/100, 80/100/120, 100/120 | 1045 carbon steel |
| `FJKF` | plain thread end, flange at the tip | 12, 16, 20 | 60/80/100, 80/100/120, 100/120 | 1045 carbon steel |

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker, and with the near
code where there is one (`FJKB30` names `FJKBB30`, `FJKBF12100` names `FJKBF12-100`).

## What is modeled

The bolt lies along X with the end you turn at x = 0 and the top of the spherical tip at x = L, so L includes both ends. The loose nut is a
second body.

- **Square end:** end face of diameter J and a 30 degree chamfer (M30 only, see below), a square of H across the flats with its corners trimmed to K, up to l; the
  thread; a 60 degree chamfer down to the pilot d, its foot E from the top of the tip; the round r at the root and at the tip edge; the
  sphere SR. The corners of the square point up and to the sides.
- **Hexagon end:** a hexagon of A across the flats, 10 long, corners up and down; the thread; a chamfer; the pilot d, 6 to the top of the
  sphere SR.
- **Flanged tip:** the thread from the plain end up to L1 from the tip, a plain neck, a hexagon flange B x T whose outer face is E from the
  top of the tip, the pilot d with the rounds r, the sphere SR.

Threads are cosmetic, with the printed pitch.

## Approximate, and not checked

- The place of the loose nut, its chamfers and the thread in its bore; the chamfers of the flange; thread end rounds and chamfers drawn
  without a size.
- Hexagon end: the cone from the hexagon to the thread (2.4 mm) and the thread end chamfer (1.7 mm) are scaled from the drawing.
- Square end M12 to M24: the page prints J equal to H, so the 30 degree chamfer would only touch the flats. It is left out, and J and the
  angle are not checked there.
- The chamfer drawn on the end face of the hexagon end.
- F on the square end follows from SR and d; the page prints it rounded.
- `FJKBB30`: the printed K 25 is beyond the 24.04 mm the corners of an H 17 square reach, so the corners stay sharp.
- `FJKBB20`: the page prints the pitch 2.5 in both its Coarse and its Fine column; it is built as printed. Confirm the pitch with the maker.
