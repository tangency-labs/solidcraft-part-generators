# MISUMI small idlers for roller chain

`misumi.sdrch.small-idler` 0.1.0: toothless idlers with a ball bearing; the chain runs with its rollers on the land in the middle. Source: MISUMI FA
catalog 2019 US, p.1528. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`SDRCH<No.>-<D>`, for example `SDRCH40-60`. The number is the chain number, D the outside diameter.

| No. | D |
| --- | --- |
| 35 | 30, 40, 50 |
| 40 | 40, 50, 60 |
| 50 | 50, 60, 70 |
| 60 | 60, 70 |

That is 11 codes, and `codes.txt` builds all of them. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft
and from the checker. A code that lacks the hyphen is answered with the code it stands for.

## What is modeled

Two bodies on the X axis: the idler, and the bearing in it. x = 0 is the end the bearing goes in from; the smaller opening is at the +X end.

- **Printed and checked:** outside D and width T of the land, the step H down to the shoulders (on the radius), overall length L, bearing seat D1, opening
  dh, the distance S from both ends to the bearing, and the bearing's bore d, outside D1 and width B.
- **Simplified:** the bearing is a plain ring, without balls, shields and edge radii.
- **Left out:** the retaining ring and its groove, which the page draws without a size. The ring's part number is stored on the part.
- **Drawn without a number:** the land stands in the middle of L.
- **Not checked:** material, hardness and surface treatment.
