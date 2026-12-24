# MISUMI motor adapter centering tools for LX actuators

`misumi.jiglx.centering-tool` 0.1.0: turned aluminum tools that center a motor adapter plate on an LX20, LX26, LX30 or LX45 actuator. Source:
MISUMI FA catalog 2019 US, pp.528, 532, 536 and 540. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`JIGLX<series>-<D>`, for example `JIGLX20-20`.

| Code | For adapter plates | D | T | D1 | L | d | d1 | l |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `JIGLX20-20` | A2028 | 20 | 17 | 15 | 43 | 8 | 4 | 10 |
| `JIGLX20-30` | A2038, A2040 | 30 | 13 | 15 | 47 | 8 | 4 | 10 |
| `JIGLX26-20` | A2628 | 20 | 17 | 15 | 47.5 | 8 | 5 | 12 |
| `JIGLX26-30` | A2638, A2640 | 30 | 13 | 15 | 49.5 | 8 | 5 | 11 |
| `JIGLX30-30` | A3038, A3040 | 30 | 13 | 20 | 52.5 | 10 | 6 | 10 |
| `JIGLX30-38.1` | T3056.4 | 38.1 | 12 | 20 | 51 | 10 | 6 | 10 |
| `JIGLX30-36` | T3060 | 36 | 12 | 20 | 53 | 10 | 6 | 10 |
| `JIGLX45-30` | A4538, A4540 | 30 | 22 | 25 | 62 | 15 | 10 | 20 |
| `JIGLX45-50` | A4560, MA4560 | 50 | 13.5 | 25 | 61.5 | 15 | 10 | 20 |
| `JIGLX45-36` | T4560 | 36 | 22 | 25 | 62 | 15 | 10 | 20 |

Any other code is refused with the printed list, in the same words from SolidCraft and from the checker.

## What is modeled

The tool lies along the X axis. The thick end, D across and T long, starts at x = 0; the thin end D1 reaches x = L. The bore d is open at the thick
end and stops l before the thin end, where the hole d1 takes over.

- **Drawn at nominal size:** every dimension.
- **Left out:** the small edge breaks, which have no printed size.
- **Not checked:** tolerance classes, concentricity, material, surface treatment.
