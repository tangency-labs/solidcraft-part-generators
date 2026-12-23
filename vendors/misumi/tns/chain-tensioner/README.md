# MISUMI chain tensioner link bars and slide plates for tension

`misumi.tns.chain-tensioner` 0.1.0: the link bar tensioners TNSRL and TNSNL (a clamp bar with its tension pin) and the slide plates SDPT.
Source: MISUMI FA catalog 2019 US, p.1530. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Fields | Count |
| --- | --- | --- |
| `TNSRL<D>-Y<Y>-F<F>-L<L>`, for example `TNSRL15-Y12-F10-L50` (black oxide); `TNSNL...` (electroless nickel plating) | D 6, 8, 10, 12, 15, 17, 20; Y 7 to 50; F 6 to 75 (D 6 to 10) or 10 to 75 (D 12 to 20); L 30 to 200; whole mm | 7 sizes |
| `SDPT<D>`, for example `SDPT8` | D 8, 10, 12 | 3 sizes |

A code the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker. A link bar code that lacks a
hyphen or the letters is answered with the code it stands for. `THBS` (the idler set of p.1531) is refused as not modeled: the page does not size
the diameters or thread of its eccentric pin.

## What is modeled

**Link bar** (bodies `Link bar` and `Tension pin`). The pin axis is Z, the face of the bar toward the idler is z = 0 and the second hole is at +X.

- **Printed:** B, T, both P holes with L between them, H/2+3 (H/2+5 for D 20) before the pin hole, G after the second hole (together the printed
  overall length), the 1.5 clamp slit, the N clearance hole E beyond the second hole (on -Y, seen from the pin side), the tapped half at the
  included screw's nominal diameter (+Y); on the pin P, M (thread M x 2 - 3 long from the tip), the 5 thick collar H with its flats W, the boss V
  up to Y, the idler seat D for F, the ring groove diameter d.
- **Scaled from the drawing:** the width of the ring groove and the length of the pin end beyond it.
- **Not modeled:** the idler (optional), retaining ring, clamp screw, nuts, washers, chamfers and the small corner radius at the collar.

**Slide plate.** The outer face of the tab is x = 0, the base face z = 0.

- **Printed:** A, B, T, H, the tab width C, the D hole at A/2 (25.5 for D 10) and B/2, two slots of width G, F apart, with their end centers J and
  J + E from the tab face, and R0.5 on the far top edge.
- **Scaled from the drawing:** the inner radius at the tab, marked R without a value.
- **Not modeled:** the corner rounds of the plate and tab outline, which have no value.
