# MISUMI extra low and ultra low head screws

`misumi.cbss.low-head-screw` 0.1.0: cap screws whose heads need no countersink. Source: MISUMI FA catalog 2019 US, p.2394 (extra low
head) and p.2395 (ultra low head). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>-<L>`, for example `CBSA6-12`, `CBSTSR3-8` or `CBSKE5-16`: type, thread size, length under the head in mm. Only the M and L
cells the catalog marks as offered are accepted.

| Types | Head, socket | Sizes M | Material |
| --- | --- | --- | --- |
| `CBSS`, `CBSA` | extra low, hexagon | 2, 2.5, 3, 4, 5, 6, 8, 10 | 4137 alloy steel: black oxide, trivalent chromate |
| `CBSM`, `CBSR` | extra low, hexagon | 3, 4, 5, 6, 8 | 4137 alloy steel: bright chromate (not RoHS), low temperature black chrome |
| `CBSTS` | extra low, hexagon | 2, 2.5, 3, 4, 5, 6, 8, 10 | 304 stainless steel |
| `CBSTSR`, `CBSTNR`, `CBSTBR` | ultra low, hexagon | 2, 2.5, 3, 4, 5, 6 | 304 stainless steel; 4137 alloy steel, white or black nickel |
| `CBSSE`, `CBSKE` | ultra low, hexalobular | 2, 2.6, 3, 4, 5 | carburized carbon steel wire, nickel or black nickel |
| `CBSTSE` | ultra low, hexalobular | 2, 2.6, 3, 4, 5, 6 | 304 stainless steel or equivalent |

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker: a size the type does not
have (with the M2.5 or M2.6 code when that one exists), a length that is not marked (with the marked list), or a missing hyphen.

## What is modeled

The screw lies along X: head top face at x = -head height, underside at x = 0, tip at x = L.

- **Printed and checked:** the head diameter A, the head height (E, or 1.5 with its footnotes), L, M, the socket depth t, the hex width B
  and the underside fillet r. The ultra low heads also have the printed 20 to 42 degree edge on the top face.
- **Built at a printed limit:** t at its maximum (hexagon) or minimum (hexalobular); r at its minimum (hexagon) or maximum
  (hexalobular). On the extra low heads t runs past the head into the shank, as drawn.
- **Scaled from the drawing, never verified:** the width of the top chamfer (ultra low hexagon), the dome height and the recess diameter
  (hexalobular).
- **Approximate:** the 30 degree choice, the dome drawn as a cone, the six point star of the hexalobular recess.
- **Not modeled:** thread helix, run-out (e), tip chamfer.

## Left out

The CMM hexalobular wrenches and the CME hexagon wrenches on p.2395.
