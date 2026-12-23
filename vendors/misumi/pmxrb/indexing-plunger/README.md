# MISUMI indexing plungers

`misumi.pmxrb.indexing-plunger` 0.1.0: spring-loaded locking pins that are drawn back with a lever, a switch lever or a push button, and one
that is mounted with a plate. Source: MISUMI FA catalog 2019 US, p.1770 and p.1771. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

| Types | Part | Codes |
| --- | --- | --- |
| `PMXRB`, `PMXRM` | lever, coarse thread; black oxide or nickel plated | `PMXRB10`, `PMXRB12` |
| `PXVB`, `PXVBK`, `SPXVB`, `SPXVBK` | lever with cap, fine thread; K with lock nut, S stainless steel | `PXVB16-6`, `-8`, `-10`; `PXVB20-8`, `-10`, `-12` |
| `PMXSR`, `PXSR` | switch lever; coarse or fine thread | `PMXSR12`, `PMXSR16`, `PMXSR20` |
| `PMXPB`, `PMXPM` | push button, coarse thread; black oxide or nickel plated | `PMXPB10`, `PMXPB12`, `PMXPB16` |
| `PXSP`, `PXSPL` | plate mounted | `PXSP6`, `PXSPL6` |

That is 42 codes, and `codes.txt` builds every one. The number after the type is the thread size M; on the plate mounted types it is the pin
diameter B. The PXVB types take B as a second field. Any other size is refused with the printed list, in the same words from SolidCraft and from
the checker. A PXVB code without B, or without its hyphen, is answered with the codes it can stand for.

## What is modeled

The part lies along X with the pin fully out: the pin tip is at x = 0 and the body follows on +X. Levers point to +Y. The lock nut is a body of its own.

- **PXSPL and PXSP are mirror images.** With the pin down, seen from the knob, PXSPL has the mounting plate on the left and the catch piece on
  the right; PXSP has the plate on the right and the catch piece on the left. In the model the knob faces +Z and the plate lies toward +Y for PXSPL
  and toward -Y for PXSP.
- **Printed and checked:** pin diameter and length, round pin end R, thread size and pitch, body lengths, reach and height of the levers, both
  hexagons, button and plastic body diameters, and every dimension of the plate mounted types.
- **Drawn at the middle of the limits:** where B is printed -0.02/-0.04, the pin is B - 0.03 mm.
- **Chosen:** the width of the lever of PMXRB, PMXRM, PXVB, PXVBK, SPXVB and SPXVBK, which the page neither prints nor draws (appearance, approximate, never checked).
- **The PMXRB drawing is not to its table:** it shows the pin thicker and longer (about 8 mm for M12, where the table prints B 6 and S 6).
  The table is used.
- **Scaled from the drawing, never checked:** the place of the lock nut; neck, stem, fork and threaded length of PMXSR and PXSR; neck, threaded
  length, plastic body height, shaft and button height of PMXPB and PMXPM; collar round, knob hub, shaft and rim, and catch piece of PXSP and PXSPL.
- **Not modeled:** the spring and the inside of the body, chamfers, the slanted split under the lever, the slot and pivot pin of the fork.

The full list is `not_guaranteed` in `generator.toml`.

## Other generators

The spring plungers and micro spring pins of p.1760 and p.1761 are made by `misumi.pjl.spring-plunger`.
