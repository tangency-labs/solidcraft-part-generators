# MISUMI round magnets

`misumi.hxn.round-magnet` 0.1.0: the round neodymium and samarium-cobalt magnets. Source: MISUMI FA catalog 2019 US, p.2474. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `HXN6-3` (diameter 6, length 3 mm). HXNJ has one L for each D and is ordered without it: `HXNJ3`.

| Type | Magnet | Surface | Heat | Magnetized | L tolerance | Sizes |
| --- | --- | --- | --- | --- | --- | --- |
| `HXNN` | powerful neodymium | nickel | 60 C | along the axis | 0/-0.1 | 58 |
| `HXN` | neodymium | nickel | 80 C | along the axis | 0/-0.1 | 58 |
| `HXNH` | heat-resistant neodymium | nickel | 150 C | along the axis | 0/-0.1 | 58 |
| `HXMS` | samarium-cobalt | nickel | 200 C | along the axis | 0/-0.1 | 43 |
| `HXNJ` | neodymium | epoxy resin | 80 C | along the axis | +/-0.1 | 6 |
| `RHXN` | neodymium | nickel | 80 C | across the diameter | 0/-0.2 | 5 |

That is 228 codes. D is 1 to 20 mm (tolerance 0/-0.2). A size with a dash in a type's column is refused with the lengths or diameters that
the type does have, and a code with one hyphen missing is answered with the code it stands for.

## What is modeled

A plain cylinder along the Z axis from z = 0 to z = L, at the nominal D and L.

- **Printed and checked:** D and L, each against its printed limits.
- **Appearance, approximate:** sharp edges; the drawings size no chamfer or plating radius.
- **Not modeled or checked:** the poles and their color marks, the material and coating, temperature, attraction force and flux density.

HXNN4-1 and HXNN5-1 print an attraction force but a dash for the flux density; they are offered.
