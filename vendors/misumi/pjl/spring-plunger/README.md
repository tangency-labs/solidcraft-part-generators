# MISUMI micro spring pins and spring plungers (JJPPN, PJLTP, PJHTP, PJLH, PJLR, PJHR)

Version 0.1.1, from MISUMI's 2019 US catalog, p.1760 and p.1761. Every data row in `data/` cites its source in `sources.toml`. No MISUMI
CAD or images are included.

## Codes

| Code | Part | Values |
| --- | --- | --- |
| `JJPPN<M>-<D>` | micro spring pin | `JJPPN2-1.5` `JJPPN3-2.5` `JJPPN4-3.5` `JJPPN5-4.5` |
| `PJLTP<M>-<S>`, `PJHTP<M>-<S>` | plunger with a tapped pin end, light or heavy load | M12: S 15, 20; M16 and M20: S 15, 20, 30 |
| `PJLH<M>-<S>` | hex socket body, light load | M8: S 3, 5; M10 and M12: S 5, 10 |
| `PJLR<M>-<S>`, `PJHR<M>-<S>` | hexagon ball nose pin, light or heavy load | M10: S 5, 10; M12: S 5, 10, 15; M16: S 10, 15, 20 |

## What is modeled

The part lies along X with the pin fully out, as the page draws it: the pin nose at x = 0, the body on +X. Checked: the overall length,
the stroke and body lengths, the printed diameters, the collar and pin flats, the tapped pin end, the hexagon nose with its radius R and
the hex socket across flats.

Appearance, approximate (never checked): the JJPPN rod under the spring, the diameter of the reduced far end, the hex socket depth of PJLR and PJHR and the tap drill.

## Left out

The spring, chamfers, the hex socket of PJLTP and PJHTP, and of PJLH both B2 (at the pin end, around the pin) and B1 (at the far
end), for which no depth is drawn, the round nose of PJLH (no radius printed), the
JJPPN nuts alteration. The page offers the hex socket body with light load only.

Not made, endorsed or checked by MISUMI.
