# MISUMI plastic knobs

`misumi.nmm.plastic-knob` 0.1.0: the eight plastic knobs of the MISUMI FA catalog 2019 US, pp.3220-3221, with a stud or a tapped insert.
Every data row in `data/` cites those pages. Not made, endorsed or checked by MISUMI.

## Codes

| Knob | Threaded | Tapped | Code | Sizes |
| --- | --- | --- | --- | --- |
| Mushroom | `NMM` | `NMF` | `<type><M>-<D>`, `NMM5-17` | M5 to M8 |
| Butterfly | `NWGMC` | none | `NWGMC<M>-<L>`, `NWGMC3-10` | M3 to M5 |
| Wing | `NWGM` | `NWGF` | `<type><M>-<D>`, `NWGM5-30` | M4 to M8 |
| Three-lobed | `NTM` | `NTLF` | `NTM8-30`, `NTLF8` | M5 to M10 |
| Star | `NKPM` | `NKPF` | `<type><M>-<B or R>` (black or red), `NKPF8-R` | M5 to M12 |
| Cross | `NCRM` | `NCRF` | `NCRM6-30`, `NCRF6` | M6 to M12 |
| Five-lobed | `NPEM` | `NPEF` | `NPEM5-10`, `NPEF5` | M5 to M10 |
| Six-lobed | `NHM`, `NHMS` (stainless stud) | `NHF` | `NHM10-50`, `NHF10` | M5 to M12; no `NHMS5` |

A stud length L is one of those printed for the size. A code that the pages do not offer is refused with the reason and, where one is near,
the right code, in the same words from SolidCraft and from the checker.

## What is modeled

The knob lies along the X axis: the mounting face (the end of the boss or neck) at x = 0, the head toward -X, the stud toward +X. A tapped
hole goes from the mounting face into the knob. A drawing's "up" is +Y.

- **Printed and checked:** D (the span 18 of the butterfly knob), d, H (H1 for `NPEF`), S, the stud length L, the hole depth Lf, the wing
  thickness B and its tip radius B/2, the butterfly thickness 7, D1 of the six-lobed knobs, the number of lobes and the thread.
- **Appearance, approximate:** the outline of every head (see `not_guaranteed` in `generator.toml`).
- **Scaled:** the boss length of `NPEF`, which the table does not print: 6.6, 7.8 or 8.7 mm, from the Tapped figure.
