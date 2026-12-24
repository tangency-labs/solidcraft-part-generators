# MISUMI post clamps: anti-rotation parallel and square bore

`misumi.kbyk.post-clamp` 0.1.0: clamps that hold a camera or a sensor on a post without letting it turn. The anti-rotation clamps KBYK, KBYM
and KBYS grip a post with a flat and are sold alone or with that post; the square-bore clamps join a square tube to a round bar or to a second
square tube. Source: MISUMI FA catalog 2019 US, p.2270 and p.2271. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Part | D | Count |
| --- | --- | --- | --- |
| `KBYK<D>`, `KBYM<D>`, `KBYS<D>`, for example `KBYK20` | anti-rotation clamp alone | 10, 12, 15, 20, 25 | 15 |
| `KBYKS<D>-<L>`, `KBYMS<D>-<L>`, `KBYSS<D>-<L>`, for example `KBYMS15-250` | the same clamp with its post, L long | 10 (L 100, 150, 200); 12, 15, 20 (L 100 to 300 in steps of 50); 25 (L 200, 250, 300) | 63 |
| `BLQD<D>`, `NLQD`, `ALQD`, `HLQD`, `SLQD`, for example `ALQD20` | square bore and round bore at right angles | 10, 12, 15, 20, 25 | 25 |
| `BLQQD<D>`, `NLQQD`, `ALQQD`, `HLQQD`, `SLQQD`, for example `SLQQD10` | two square bores at right angles | 10, 12, 15, 20, 25 | 25 |

Materials: KBYK 1018 carbon steel, black oxide; KBYM the same, nickel plated; KBYS 304 stainless steel. First letter of the square-bore types:
B 1045 carbon steel, black oxide; N nickel plated; A 6063 aluminum, black anodize; H clear anodize; S 304 stainless steel.

`codes.txt` builds all 128 codes. Any other code is refused with the reason, in the same words from SolidCraft and from the checker: a D or L
that is not offered (with the printed list), a set without its length, a clamp alone with a length (the set is named), a missing hyphen (the code it
stands for is named).

## What is modeled

**Anti-rotation clamp** (bodies `Clamp block`, `Clamp piece`, `Knurled screw`, and `Post` in a set). The shaft bore is the Z axis; the tapped
holes are at +X, the knurled screw is on top at +Y.

- **Printed and checked:** A, B, C, the bore D with E and P to the ends, the clamp piece bore d1 at F, open at the bottom, two tapped holes M,
  S apart, thread M x 2 deep, the knurled screw H above the block with its head D2, the post D and L with one flat at D1. B is 25 instead of 22
  for D 15 in stainless steel.
- **Scaled from the drawing, not printed:** depth of the d1 bore, length of the brass clamp piece, neck under the knurled head.
- **Chosen, never checked:** the clamp sits halfway up the post; the clamp piece is as wide as its bore, touches the flat and ends flush with the
  bottom of the block; the tap drill ends at the thread depth.
- **Not modeled:** knurl, the step on the head, the screw inside the block and its hole, drill run-out, edge breaks.

**Square-bore clamp** (body `Clamp`). The left bore is the Z axis, the second bore lies F to the right and runs along Y.

- **Printed and checked:** A, B, C, E, F, the square bore D inside its D8 limits (drawn at their middle), the round bore D1, the 2 mm slit, the
  clamp screw holes H outward from each bore and S apart (one screw for D 10 and 12), clearance hole d on one side of the slit and thread M on
  the other. The sides make the part left- or right-handed; the checker refuses the mirror image.
- **Scaled from the drawing, not printed:** the width W of the second slit: 1.1 mm (D 10 and 12), 1.5 mm (D 15), 2 mm (D 20 and 25).
- **Not modeled:** the loose cap screws, edge breaks.
