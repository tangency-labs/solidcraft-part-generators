# MISUMI rough locators

`misumi.arl.rough-locator` 0.1.0: bent flat bars with a slot that guide a sheet metal part into a fixture. Source: MISUMI FA catalog 2019 US, pp.1932, 1935
and 1936. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`ARL-<specification>`, for example `ARL-075R`; an H at the end orders the case hardened bar, for example `ARL-151RH`. All 96 printed numbers without a resin
guide are made.

| Shape | A, mm | T 9 to 10, W 32, S 10.5 to 11 | T 6 to 7, W 19, S 9 to 9.5 |
| --- | --- | --- | --- |
| L, bent toward the foot (p.1932) | 65, 90, 115, 140, 165, 190, 215, 240 | 075R, 100R, 125R, 150R, 175R, 200R, 225R, 250R | 076R, 101R, 126R, 151R, 176R, 201R, 226R, 251R |
| L, bent away from the foot (p.1935) | 75, 100, 125, 150, 175, 200, 225, 250 | 075L, 100L, 125L, 150L, 175L, 200L, 225L, 250L | 076L, 101L, 126L, 151L, 176L, 201L, 226L, 251L |
| straight (p.1936) | 145, 170, 195, 220, 245, 270, 295, 320 | 145, 170, 195, 220, 245, 270, 298, 320 | 146, 171, 196, 221, 246, 271, 299, 321 |

Refused with the reason: the locators with a resin guide (P, LP and RP numbers, pp.1931, 1933 and 1934), because their countersinks and wear plate are not
completely dimensioned, and every number the pages do not print. A number that lacks its zero or its shape letter is answered with the printed one, and
`ARL-295` with `ARL-298`.

## What is modeled

Z is up, the foot points to positive X, the face of the upright on the foot side is x = 0, Y runs across the bar from its middle. Each shape is a design of its own.

- **Printed and checked:** A from the center of the bend to the top of the foot (R numbers), to its bottom (L numbers) or to the lower end (straight); the
  60 degree end with R25.0 inside and 35.0 along it; the foot, 100 from the upright, with R10.0 inside; W; the slot, its middle 45.0 from the end.
- **Drawn at the middle of the limits:** T (9.5 or 6.5 mm) and S (10.75 or 9.25 mm).
- **Read from the drawing:** the 60.0 of the slot lies between the centers of its round ends, so the slot is about 69 mm (19 mm bars) or 71 mm (32 mm bars) long overall. The page does not say it in
  words. Measure a real part if the ends matter.
- **Not checked:** case hardening, material and general tolerances.
