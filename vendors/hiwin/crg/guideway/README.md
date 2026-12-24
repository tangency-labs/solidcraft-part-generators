# HIWIN CRG roller guideway

Version 0.2.2. Rail, block, or rail with blocks, inserted from the model number.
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
  mounting holes, side step T (CRGH, CRGW), flange thickness T1 at the bolt
  reliefs, lube ports (K1, K2, H3) and grease fitting (G, H2). Seen from the
  grease nipple end, only the left side wall steps in (+Y of the model); the
  right one (-Y) is flush with W/2. The step is a small slope, 0.5 by 0.5 mm at
  size 35 (drawn, not printed): below T on CRGH and CRGW, 5 to 5.5 mm below the
  top on CRGL.
- Center-row holes of CRGW35CC and CRGW35HC: thread 7.8 mm deep, then a pocket
  of 14 mm diameter down to the channel. Measured from the drawing on p.185; not
  printed dimensions.

See [DIMENSIONS.md](DIMENSIONS.md) for every label, its source and how it is read.

## Approximate, not guaranteed

The rail raceway profile and block channel are drawn-only values from the p.183
end view (`data/profile.csv`), read with a separate scale per axis. That view is
schematic: its x/y scale ratio is about 1.05 for the square table, 1.03 for the
low table, 1.07 for the flange table, and 1.15 for the rail alone. Half a stroke
is 0.1 to 0.2 mm. Nothing is back-solved.

End caps, grease fitting shape and diameter, port diameters and depth, bolt
relief diameter, cap chamfers, cover strip width and the G + 5 mm running gap
between blocks are appearance only. The center-row thread depth of the CRGW
sizes other than 35 is neither printed nor drawn at their size. It is scaled from
the drawing of size 35: 3.1, 2.6, 3.7, 4.5, 8.6, 10.2 and 9.2 mm for sizes 15,
20, 25, 30, 45, 55 and 65. It may differ from the real block. Rollers,
and thread helices are not modeled. End seals, second seals and scrapers are separate
bodies with printed t1 or t2 thickness, selected by the protection option. Their lateral outline uses the approximate cap envelope. The checker verifies
that each axial protection layer meets the preceding seal without a gap or overlap. Small appearance cylinders represent the printed
maximum-L projections; their diameter and lateral placement are approximate.

The end-face lube port under the grease nipple is not cut as a bore; pp.183-185 draw the nipple at one end of the block and nothing at that place on the other end. The page draws one side face of the block with its lube ports; the ports on the opposite side face are mirrored from it (approximate).
Drawn on pp.183-185 without a size and not modeled: the heads of the two cross-recessed screws on each end face, the slot low in each side of the end caps, the small notch in the middle of the rail base, the tap drill with its point below the threads of CRGH and CRGL blocks, and the chamfers at the mouths of the threads and the rail holes. The cover strip is a flat strip in the model; the page draws it lower between its ends, with a tongue bent down over each end face of the rail.

## Declared gaps

Block mass and rail kg/m (no stated density). T of the CRGL blocks: the drawing on
p.184 has no edge at that height (DRAWINGS.md, "Side walls"). A gap is never counted as a pass.
The end jigs (p.186) and mating-surface limits r1, r2, E1, E2 (p.182) are not
part of the guideway; they are out of scope. Only installation clearance H1 is checked.

## Checks

The representative `codes.txt` covers all 43 block models, eight rail sizes,
recipe configurations, protection options and grades, with standard rail length
boundaries. Python tests exercise exhaustive reader combinations without building
geometry and check recipe parameters against the cited dimensions. SolidCraft
insertion and independent geometry measurements run in CI. The results are in
`checks/`, and the `PROOF-*.md` pages show two parts against the catalog drawing.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link
update; insert the code again for the newest shape (`docs/designs.md`, "Shape
revisions"). `crg-block` and `crg-set`:

- 1: as first released. CRGH and CRGL have both side walls set in, the deeper one on
  the right; CRGW has the set-in wall on the right. Left and right are as seen from the grease nipple end.
- 2 (0.2.0): the right wall is flush with W/2 and the step is a slope on the left, as pp.183-185 draw it. The bottom
  chamfers are on their drawn sides; the left flange chamfer of CRGW starts 0.5 mm lower than the right one.

One correction is not tied to a revision. The center-row holes of CRGW35CC and
CRGW35HC were drilled to 12 mm; since 0.2.0 their thread is 7.8 mm deep with a wider
pocket below. Those of the other CRGW blocks were drilled to the height T; since
0.2.1 they are as deep as listed under the limits below. A block saved earlier gets
this when its link is updated, because a screw chosen for a deeper hole bottoms
out before it clamps. Check the length of the screws you chose for these holes.

## Out of scope

Special E blocks and rails, end jigs, mating-surface fillets and shoulders,
untabulated model combinations, nonstandard end distances and assemblies with
more than four blocks are refused or excluded. No additional body types are claimed.
