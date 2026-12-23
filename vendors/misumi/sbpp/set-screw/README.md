# MISUMI soft tip set screws and crush pads

`misumi.sbpp.set-screw` 0.1.0: hex socket set screws with a soft tip (SBPP polyacetal, SBCP brass, SBCT urethane, and the stainless
SBPPS, SBCPS, SBCTS), their socket head cap form (CBPP, CBCP, CBPPS, CBCPS) and the crush pads SEPN, SEPNS, PACK-SEPN and PACK-SEPNS.
Source: MISUMI FA catalog 2019 US, p.2410. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>-<L>` for a screw, for example `SBPP10-50` or `CBPP3-10`; `<type><M>` for a pad, for example `SEPN5`.

| Types | Thread M | L |
| --- | --- | --- |
| `SBPP`, `SBCP` | 3, 4, 5, 6, 8, 10, 12 | the listed lengths, those in parentheses included |
| `SBPPS`, `SBCPS` | 3, 4, 5, 6, 8, 10, 12 | the listed lengths without parentheses |
| `SBCT`, `SBCTS` | 5, 6, 8, 10, 12 | the listed lengths without parentheses |
| `CBPP`, `CBCP`, `CBPPS`, `CBCPS` | 3, 4, 5, 6, 8 | the listed lengths |
| `SEPN`, `PACK-SEPN` | 3, 4, 5, 6, 8, 10, 12 | |
| `SEPNS`, `PACK-SEPNS` | 3, 4, 5, 6 | |

A code that is not in the table is refused with the reason, in the same words from SolidCraft and from the checker. A code that lacks a
hyphen is answered with the code it stands for. The heading "L Configurable" on the page comes with no range or increment, so only the
listed lengths are read.

## What is modeled

The part lies along the X axis.

- **Screws, printed and checked:** L (the threaded body, without the tip), the tip d and S, the thread size M, the hex socket B, and for the
  set screws the minimum socket depth C. The cap form adds the head A and E.
- **Screws, approximate:** the socket depth of the cap form is not printed; it is scaled from the drawing (1.2 to 3.0 mm).
- **Pads:** d, t and the chamfer C on both edges. SEPNS prints C<0.1; 0.05 mm is drawn.
- **Left out:** thread pitch and helix (the page says coarse, without a number), the screws' end chamfers, the hidden seat of the pad in
  the screw, the run-out length (e) of the cap form.

The dog point screws on the facing page (MSSG, CBBG and their configurable forms) are not part of this generator.
