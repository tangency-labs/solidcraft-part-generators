# MISUMI hexagonal posts

`misumi.slcb.hex-post` 0.1.0: hexagonal standoffs, tapped at both ends or with a stud at one end. Source: MISUMI FA catalog 2019 US, pp.2208 and
2209 (one spread). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example | B |
| --- | --- | --- | --- |
| `SLCB`, `BSLCB`, `PSLCB`: small, both ends tapped | `<type><B>-<L>` | `BSLCB5.5-12` | 4, 5, 5.5 (`BSLCB`, `PSLCB`: 5.5) |
| `SLCG`, `BSLCG`, `PSLCG`: small, one end threaded, one end tapped | `<type><B>-<L>` | `SLCG5-20` | 4, 5, 5.5 (`BSLCG`, `PSLCG`: 5.5) |
| `LSBRK`, `PLSBRK`, `SLSBRK`: L from the printed list | `<type><B>-<L>` | `LSBRK13-100` | 6 to 19 |
| `NLSFB`, `LSFB`, `PLSFB`, `BLSFB`, `SLSBFA`, `ALSFB`: any L in 0.5 mm steps | `<type><B>-<L>` | `LSFB6-48` | 5 to 32 (`ALSFB`: from 6) |
| `NLSBF`, `LSBF`, `PLSBF`, `BLSBF`, `SLSBF`, `ALSBF`: any L, chosen threads | `<type><B>-<L>-M<M>-N<N>` | `LSBF10-200-M4-N6` | 5 to 32 (`ALSBF`: from 6) |

On the last group `MD` and `ND` in place of `M` and `N` make the threads three diameters deep, for example `LSBF10-200-MD4-ND6`. One of them alone deepens its own end only: `LSBF10-26-M4-ND6` needs L of at
least 4 x 2 + 6 x 3. On the last two groups
`-LKC` allows L in 0.1 mm steps with a closer tolerance, and `-LVC` (L up to 200 mm) keeps the lengths of one order alike; neither changes the shape. A code takes one of the two: the page shows no code with both, so it is left out.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. The refusal names the right code when
there is a near one: `LSBRK13-100.5` is offered as `LSFB13-100.5`.

## What is modeled

A post along the X axis, as the side views are printed: the hexagon from x = 0 to x = L, the stud to the left of x = 0. M is the left end, N the right.

- **Printed and checked:** B across the flats, L (the hexagon only), the stud length, the thread depth of each end, the size, place and length of the
  threads. L 5 and 6 with a stud have the shorter threads of the note, 3 and 4 mm.
- **Open from end to end:** when the two printed thread depths meet, for example when L is 4 x M or less with one thread size.
- **Approximate:** the tap drill bores. Threads are cosmetic, and M2.6 has no thread feature.
- **Left out:** the drill beyond the thread (the real hole is deeper, and the page says that it may go through on short posts), the end chamfers of the
  hexagon and the stud, and the neck under the stud thread. They are drawn without a size.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

## Other generators

Round posts with a stud and configurable thread lengths are made by `misumi.neth.circular-post`.
