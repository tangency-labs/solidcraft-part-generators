# HIWIN CRG roller guideway

Version 0.1.0. Rail, block, or rail with blocks, inserted from the model number.
Source: HIWIN Linear Guideway catalog G99TE24-2410 (2024), printed pp.173-186.
Not made or endorsed by HIWIN.

## Codes

| Kind | Example | Design |
| --- | --- | --- |
| Block | `CRGW35CCZAH+ZZ+CS` | `crg-block` |
| Rail | `CRGR25R640P+CS` (`+CS` omitted: no cover strip) | `crg-rail` |
| Rail with 1 to 4 blocks | `CRGW35CC2R440ZAPII+CS` | `crg-set` |

43 block models (15 CRGH, 13 CRGL, 15 CRGW) in rail sizes 15 to 65. Options:
preload Z0, ZA (ZB in matched assemblies); accuracy H, P (SP, UP in matched
assemblies); dust protection standard, ZZ, DD, KK (sets the overall length L,
table 2-10-17). Preload and accuracy do not change the geometry. Matched rails are
counted with II, III and so on. A single rail has no numeral: p.173 does not define
it, and the other HIWIN series print this rule (pp.45, 62, 78, 94, 108, 120).

Refused, with the rule named: untabulated models, E special blocks and rails,
rail lengths outside 100-4000 mm (p.174) or not equal to 2E + (n - 1)P (p.183),
more than 4 blocks per rail, and blocks that do not fit on the rail.

## What is modeled

- Rail: section profile, length, counterbored holes (D, h, d) at pitch P with
  end distance E, cover strip to height HC.
- Block: body L1 x W from H1 to H, end caps to length L, rail channel, six
  mounting holes, side step T, flange thickness T1 at the bolt reliefs, lube
  ports (K1, K2, H3) and grease fitting (G, H2).

See [DIMENSIONS.md](DIMENSIONS.md) for every label, its source and how it is read.

## Approximate, not guaranteed

The rail raceway profile and block channel are drawn-only values from the p.183
end view (`data/profile.csv`), read with a separate scale per axis. That view is
schematic: its x/y scale ratio is about 1.05 for the square table, 1.03 for the
low table, 1.07 for the flange table, and 1.15 for the rail alone. Half a stroke
is 0.1 to 0.2 mm. Nothing is back-solved.

End caps, grease fitting shape and diameter, port diameters and depth, bolt
relief diameter, side chamfers, cover strip width, the flange center-row hole
depth and the G + 5 mm running gap between blocks are appearance only. Rollers,
and thread helices are not modeled. End seals, second seals and scrapers are separate
bodies with printed t1 or t2 thickness, selected by the protection option. Their lateral outline uses the approximate cap envelope. The checker verifies
that each axial protection layer meets the preceding seal without a gap or overlap. Small appearance cylinders represent the printed
maximum-L projections; their diameter and lateral placement are approximate.

## Declared gaps

Block mass and rail kg/m (no stated density). A gap is never counted as a pass.
The end jigs (p.186) and mating-surface limits r1, r2, E1, E2 (p.182) are not
part of the guideway; they are out of scope. Only installation clearance H1 is checked.

## Checks

The representative `codes.txt` covers all 43 block models, eight rail sizes,
recipe configurations, protection options and grades, with standard rail length
boundaries. Python tests exercise exhaustive reader combinations without building
geometry and check recipe parameters against the cited dimensions. SolidCraft
insertion and independent geometry measurements run in CI. The results are in
`checks/`, and the `PROOF-*.md` pages show two parts against the catalog drawing.

## Out of scope

Special E blocks and rails, end jigs, mating-surface fillets and shoulders,
untabulated model combinations, nonstandard end distances and assemblies with
more than four blocks are refused or excluded. No additional body types are claimed.
