# SKF GE radial spherical plain bearings

Version 0.1.0: radial spherical plain bearings, metric sizes, from the SKF catalog "Spherical plain bearings and rod ends"
(steel/steel GE .. E and GE .. ES, maintenance-free GE .. C and GE .. CJ2), as used in Voron printers. Every data row in `data/`
cites its source in `sources.toml`. No SKF CAD or images are included.

## Codes

`GE<d><suffix>`: SKF's designation with the spaces dropped (SKF prints `GE 5 E`), the bore d in millimeters and the suffix.

| Suffix | Catalog page (printed) | Sizes d (mm) | Codes | Example |
| --- | --- | --- | --- | --- |
| `E` steel/steel | p.104 | 4, 5, 6, 8, 10, 12 | 6 | `GE5E` |
| `ES` steel/steel | p.104 | 15, 17, 20, 25, 30, 35, 40 | 7 | `GE15ES` |
| `C` maintenance-free | p.132 | 4, 6, 8, 10, 12, 15, 17, 20, 25, 30 | 10 | `GE6C` |
| `CJ2` maintenance-free | p.132 | 35, 40, 45, 50, 60 | 5 | `GE35CJ2` |

Only designations the catalog prints are accepted; any other is refused with the sizes the catalog prints for that suffix.
`codes.txt` builds a sample of each suffix; `tests/test_skf_ge.py` reads every row.

## Voron bearing covered

- GE5C spherical bearing (5 x 14 x 6, outer ring 4): `GE5E`. SKF prints no GE 5 C: the 5 mm bore is printed only for the
  steel/steel GE 5 E, whose d, D, B and C (5, 14, 6, 4) are the size a GE5C is sold in. The catalog's maintenance-free GE .. C
  series skips 5 mm, so a `GE5C` code is refused. The dimensions are the same, the sliding pair is not: GE 5 E is steel/steel
  (it needs lubrication), the GE5C of a Voron bill of materials is the PTFE-lined maintenance-free kind. Order the
  maintenance-free part from another source.

## What is modeled

- Two bodies along X: the inner ring from x = 0 to x = B (bore d) and the outer ring (outside diameter D, width C) centered on
  it, both revolved around X and sharing one sphere.
- Printed and checked: d, D, B and C.
- Appearance, approximate (never checked): the sphere. The product tables print no sphere diameter dk, so the model sizes it
  from the ring thickness (`data/appearance.csv`). The groove, the seals, the split, the chamfers and the radii r1 and r2 are not drawn.
- Printed, stored, not modeled: the angle of tilt, the load ratings and the mass.

## Left out

The heavy-duty GEH series, the sealed ES-2RS and ES-2LS versions, the ESL multi-groove version, the GE .. CJ2-2RS versions, the
rod ends and the angular contact and thrust spherical plain bearings. The product pages on skf.com are rendered by script and
print no table text, so the catalog PDF is the source; a later edition may differ from the one cited.

Not made, endorsed or checked by SKF.
