# MISUMI clamp plates, shims and swivel pad screws

`misumi.pcwn.clamp-plate` 0.1.0: clamp plates PCWN, PCW and PCWJ, their slotted shims CPWC, and grub screw sets with a swivel pad: ball
point SGBS and SGBSN, thrust point SGTS, SGTP and SGTPP, stainless SGKS, rubber pad SGKG, flanged pad SGKA.
Source: MISUMI FA catalog 2019 US, pp.1720 and 1721. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><A>-<T>-<L>` for a plate or shim, for example `PCWN50-20-100` or `CPWC50-2-75`; `<type><M>-<L>` for a set, for example `SGBS10-50`.
502 codes in all.

| Types | A or M | T | L |
| --- | --- | --- | --- |
| `PCWN`, `PCW`, `PCWJ` | A 12, 15, 16, 19, 25, 30, 40, 50 | 12, 15, 20 | 30 (A 12 to 16 only), 50, 75, 100 |
| `CPWC` | A as above | 0.1, 0.2, 0.5, 1, 2, 4 | as above |
| `SGBS`, `SGBSN` | M 8, 10, 12 | | the three listed lengths of the size, 40 to 100 |
| `SGTS` | M 6, 8, 10, 12, 16, 20 | | the listed lengths, 30 to 150 |
| `SGTP`, `SGTPP` | M 8, 10, 12, 16 | | the listed lengths, 40 to 125 |
| `SGKS` | M 4, 6, 8, 10 | | the listed lengths, 30 to 80 |
| `SGKG`, `SGKA` | M 4, 6, 8, 10, 12, 16 | | the listed lengths, 30 to 125 |

A code that is not in the table is refused with the reason, in the same words from SolidCraft and from the checker. A code that lacks a
hyphen is answered with the code it stands for. SGTP and SGTPP have no M6 and M20: the refusal names the SGTS code of that size.

## What is modeled

- **Clamp plates:** A, L, T, both counterbored holes (X, Y, d, d1, h) and the R1 rounds of the work face. The part stands on its mounting
  face, the work face up. PCWJ has no rounds.
- **Shims:** A, L, T and the two slots (D, b, e), open to one long side.
- **Sets:** the part lies along the X axis, the pad's work face at x = 0 and the socket or slot at the far end. Screw and pad are separate
  bodies in the position the page draws; SGTPP adds the cap, SGKG the rubber face. SGBS and SGT sets ship unassembled. L leaves the pad
  out for SGBS and SGT, and includes it for SGKS, SGKG and SGKA, as drawn.

## What is not checked

Sizes the page does not print are measured on its drawing and rounded down to 0.1 mm: socket, slot and pad bore depths, the dome height, some necks,
bosses and cones. The full list is under `not_guaranteed` in `generator.toml`; the check shows each as a declared gap. Retaining rings, small rounds
and chamfers without a size, and the hidden joint of SGKS, SGKG and SGKA are left out.
Because those values are scaled one by one, the screw and the pad of SGTS, SGTP and SGTPP overlap at the bottom of the pad bore, by up
to 1.4 mm of radius.
