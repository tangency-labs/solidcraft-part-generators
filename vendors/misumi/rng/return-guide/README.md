# MISUMI return guides

`misumi.rng.return-guide` 0.1.0: quarter-round guides of UHMW polyethylene that lead a double speed chain around the end of its aluminum extrusion.
Source: MISUMI FA catalog 2019 US, p.1522. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`RNG3`, `RNG4` and `RNG5`: 3 codes, and `codes.txt` builds all of them. `RNG<No.>-SET` adds a bracket set, which is not modeled: it is refused and the
answer names the guide alone. Any other number is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body. The flat back is x = 0, the flat bottom z = 0, and the rounded side with the groove looks to +X and +Z.

- **Printed and checked:** the width A, the groove B with its depth D, the radii R and r and their center G behind the back and below the bottom, and the
  two threads M with their distance C, their depth F and their place E below the top edge of the back.
- **Approximate:** the tap drill diameters, which the page does not print, and the flat end of the threaded holes: the drill runs on without a size.
- **Not modeled:** the bracket set.
- **Not checked:** the material.
