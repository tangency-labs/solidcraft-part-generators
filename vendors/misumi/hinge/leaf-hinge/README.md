# MISUMI hinges for aluminum extrusions

`misumi.hinge.leaf-hinge` 0.1.0: the hinges SHPSNA (slotted holes) and SHHPSZ (heavy loads), and the detachable hinges HHPNL/HHPNR (extruded),
HHPNLK/HHPNRK (cast) and HHPNDLK/HHPNDRK (cast, for two different extrusion sizes). Source: MISUMI FA catalog 2019 US, pp.2940 and 2941.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>`, for example `SHPSNA6`, `HHPNL6`, `HHPNRK-B8-45` or `HHPNDLK845-5`.

| Types | No. | Material |
| --- | --- | --- |
| `SHPSNA` | 5, 6, 8 | 304 stainless steel |
| `SHHPSZ` | 6, 8, 8-45 | 316 stainless steel, cast |
| `HHPNL` left-hand, `HHPNR` right-hand | 5, 6, 8 | 6063-T5 aluminum alloy, anodized |
| `HHPNLK` left-hand, `HHPNRK` right-hand; `-B` black, `-S` silver metallic | 5-25, 6, 8, 8-45 | ADC12 casting, shot blasted, or baked finish with `-B` and `-S` |
| `HHPNDLK` left-hand, `HHPNDRK` right-hand | 6-5, 8-5, 845-5, 8-6, 845-6 | ADC12 casting, shot blasted |

That is 46 codes; `codes.txt` builds all of them. Any other code is refused with the reason, in the same words from SolidCraft and from the
checker, and with the right code where there is a near one: `HHPNLK845` is answered with `HHPNLK8-45`, `HHPNL8-45` with `HHPNLK8-45`,
`HHPNRK8-S` with `HHPNRK-S8`. The alterations `-SET` and `-SST` add screws and nuts to the same hinge; they are refused as not modeled, or as
not printed for the cast types, and the answer names the hinge alone.

## Left and right

Look at the **front**: the side where the knuckle stands out and where the screw heads go. The hinge lies open and flat. The detachable hinges
stand with the pin pointing **up**.

| Type | Left half | Right half |
| --- | --- | --- |
| `SHPSNA` | round holes; second and fourth knuckle from the top | slots; first and third knuckle from the top |
| `SHHPSZ` | the two outer knuckles | the middle knuckle |
| `HHPNL`, `HHPNLK` (left-hand) | **pin**, lower knuckle | upper knuckle, drops onto the pin |
| `HHPNR`, `HHPNRK` (right-hand) | upper knuckle, drops onto the pin | **pin**, lower knuckle |
| `HHPNDLK` (left-hand) | **pin**, lower knuckle; J1 and F1, holes 6.5 and 11 | upper knuckle; J2 and F2, holes d and D |
| `HHPNDRK` (right-hand) | upper knuckle; J2 and F2, holes d and D | **pin**, lower knuckle; J1 and F1, holes 6.5 and 11 |

The page draws only the left-hand types; the right-hand ones are their mirror image. For HHPNL the page shows the pin in the lower knuckle of the
left half. For the cast types it draws the pin through both knuckles and does not say which half holds it; it is given to the lower knuckle, as
on HHPNL. For SHPSNA and SHHPSZ it does not say which leaf holds the pin either, so there the pin is a body of its own.

## What is modeled

Hinge axis at x = 0, lower ends of the leaves at y = 0, back face at z = 0, front toward +z. Each half is a separate body, so it can be turned
or lifted off.

- **Printed and checked, with the side:** every column of the size tables and every number in the drawings: hole positions from the hinge axis
  and from the lower end, hole, slot, countersink and counterbore sizes, leaf thickness, height of the hinge axis, knuckle radius, widths, heights,
  CR and R1, pin diameter of SHPSNA, SHHPSZ and the cast types, the cap (1.5).
- **Read from the drawing** (`data/readings.csv`), because the page prints no size: knuckle lengths, the gaps between knuckles and leaves, the
  corner radii of SHHPSZ and of the cast types, the step in the back face of the cast types, and the counterbore depth in the J1 leaf of HHPNDLK (4.3 mm: a depth is never rounded up).
  Each size gets the smallest result against all printed heights of the same figure, rounded down to 0.1 mm; lengths along the axis scale with L.
- **Approximate, appearance only:** pin diameter and length, washer and retaining ring of HHPNL and HHPNR, and the shape of the cap.
- **Read as:** the slot size Z, two numbers, is width x overall length; the drawn slot has another proportion. The countersinks are 90 degrees, as
  drawn.
- **Left out:** the bushings and the gap around the pin (the bore is drawn at the pin diameter), the seam of the rolled SHPSNA knuckles, the
  short straight wall beside the HHPNL knuckles, small fillets, screws and nuts.
- **Not checked:** material, surface treatment, mass and allowable load. They are stated as printed; the load is for two hinges.
