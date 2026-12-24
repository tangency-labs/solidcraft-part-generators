# MISUMI oil-free resin washers

`misumi.jzw.resin-washer` 0.1.0: flat washers in filled polyacetal. Source: MISUMI FA catalog 2019 US, p.465. Every data row in `data/` cites it.
Not made, endorsed or checked by MISUMI.

## Codes

`JZW<No.>`, for example `JZW10`. The number is not always the hole:

| Code | T | d (hole) | D (outside) |
| --- | --- | --- | --- |
| `JZW8` | 1.5 | 8.5 | 17 |
| `JZW10` | 2 | 10.5 | 24 |
| `JZW12` | 2 | 12.5 | 28 |
| `JZW17` | 2 | 17 | 30 |
| `JZW21` | 2 | 21 | 37 |
| `JZW23` | 2 | 23 | 39 |

Any other number is refused with the printed list, in the same words from SolidCraft and from the checker.

## What is modeled

The washer lies along the X axis, from x = 0 to x = T. T, d and D are drawn at their nominal values; the check accepts the printed limits
(T +/-0.1, d and D +/-0.3).

- **Left out:** the gate cut, a small flat of 0.5 mm or less on the outside. The page prints neither its place nor its width.
- **Not checked:** material, allowable temperature.

## Other generators

The polyacetal bushings are in `misumi.jzb.resin-bushing`.
