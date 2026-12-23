# MISUMI offset, stepped, spring and torque hinges

`misumi.hhsoy.hinge` 0.1.0, from the MISUMI FA catalog 2019 US, pp.3260 and 3261. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

`<type><size>`, for example `HHSOY40`, `HHSD3.2` or `HHPTF8-6`.

| Type | Sizes | Material |
| --- | --- | --- |
| `HHSOY` offset mounting holes | 40, 50, 75 | 304 stainless steel |
| `HHPSSD` stepped | 5, 6 | 304 stainless steel |
| `HHSD` stepped on both leaves; the size is T | 1.2, 2.3, 3.2, 5 | 304 stainless steel, buffed |
| `HHSP` spring loaded; the size is L | 20, 25, 38, 51 | 304 stainless steel |
| `HHPT` fixed torque | 3, 7, 15 | 304 and 303 stainless steel, polyacetal |
| `HHPTF` adjustable torque; `HHPTFB` black | 6, 8-6, 8 | 6063 aluminum alloy, anodized |

That is 22 codes; `codes.txt` builds all of them. Any other code is refused with the reason, in the same words from SolidCraft and from the
checker. The alterations `-SET` and `-SST` add screws and nuts to the same hinge and are refused.

## Left and right

Seen from the front (the knuckle side), lying open and flat, lower end at the bottom.

| Type | Left leaf | Right leaf |
| --- | --- | --- |
| `HHSOY40`, `50` | low holes; knuckles at both ends | high holes; middle knuckle, half of L |
| `HHSOY75` | high holes; second and fourth knuckle | low holes; first, third and fifth knuckle |
| `HHPSSD` | 5 mm higher; middle knuckle | lower; both end knuckles |
| `HHSD` | T higher; second and fourth knuckle | lower; first, third and fifth knuckle |
| `HHSP` | both end knuckles | the two knuckles beside the spring |
| `HHPT` | flat vane | vane with the upright |
| `HHPTF` | both end knuckles; J and P1 | middle knuckle; P2 |

## What is modeled

Hinge axis at x = 0, lower ends of the leaves at y = 0, lowest face at z = 0, knuckle toward +z. The position is the one the page draws; the
spring hinge is drawn open flat, not in its free state. HHPT is a single body.

- **Printed and checked, with the side:** hole positions and sizes, counterbores, leaf thickness, the steps, axis height, widths and lengths,
  knuckle width, printed pin diameters, the corner radius of HHPT.
- **Read from the drawing** (`data/readings.csv`), each the smallest result against the printed lengths of its figure, rounded down to 0.1 mm:
  pin diameter and knuckle gap of HHSOY, corner radius of HHSOY75 and HHSD, knuckle lengths, the bushing gap of HHPTF, barrel length and
  upright position of HHPT. HHSOY knuckles are the drawn quarters or fifths of L. The check lists these as gaps and does not compare them, nor the body volumes, which depend on them.
- **Appearance, approximate:** the barrel, upright and vane outline of HHPT (`R` is read as the barrel diameter), the round knuckle housing of
  HHPTF, including the flat side of its right leaf's knuckle, which no view shows.
- **Left out:** springs, friction parts, bushings, adjusting screw, bend radii, seams, the gap around the pin, screws and nuts.
- **Not checked:** material, surface treatment, mass, load, spring load and torque.
