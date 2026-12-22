# HIWIN RG roller type linear guideway

`hiwin.rg.guideway` 0.1.1 builds catalog envelope models of RGR rails,
RGH-CA/HA square blocks and RGW-CC/HC flange blocks, alone or on a rail.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), pp.152-168.
Status: needs review. Not made, endorsed or checked by HIWIN.

## Coverage

All 30 printed block rows and SS (default), ZZ, DD and KK lengths are
represented by 120 configuration rows. Rail lengths span 100-4000 mm;
nonstandard end distances follow p.165 (decimal lengths such as 3,982.5 mm
stay). Assemblies support 1, 2, 3 and 4 blocks per rail. The ordered blocks,
the gap between them (the grease fitting length G plus 5 mm, so a fitting never
reaches the next block) and a fitting G beyond each outer block must fit the
rail, or the code is refused. E2, RC, preload, precision and matched-rail
numerals carry metadata; only dust options change the block envelope. A single
rail has no numeral (RGH25CA1R640ZAP, not RGH25CA1R640ZAPI); II and above use I, V
and X only.

`codes.txt` selects configuration rows, every rail size, length endpoints and
option examples. Python tests exercise the full suffix grammar and computed
lengths without building geometry.

## Checks

The independent checker reads catalog data and measures envelopes, nominal
mounting bores, hole patterns, rail pitch, end distances and counterbores,
plus printed port locations. Tests cover missing evidence and displaced or
incorrect dimensions. `checks/` holds the spec check of every code in
`codes.txt` for each tested SolidCraft version.

## Gaps

Block profiles, rail mounting bolts, mass and drawing
overlays remain declared GAPs. No density is assumed. RGW outer four bores pass through the sloped underside; T1 thread depth is unmodeled;
the two center nominal M bores open into the rail channel (p.168 end view).
Center thread depth and the wider lower bore diameter are not printed and
remain GAPs; the wider lower bore is omitted. T ends at an outer side-face
step, not a hole. RGH p.166 instead labels all six blind holes 6-M×l;
all six retain printed l depth.

End-component transverse envelopes, grease fitting shapes, port diameters and
depths and the block spacing are appearance, approximate. Seals, roller
block raceways and thread helices are not modeled.

## Known defects

The catalog re-read of 2026-12-22 found two drawn features that the recipes do not match. Both need a recipe change.

1. Rail outline (`data/profile.csv`, S17 p.166). Above the base, the profile follows the outer edge of the block end seal, and
   the whole outline is scaled to the seal's width and height instead of the rail's. The WR extension lines end on the
   rail base side faces, but the modeled base is 0.893 WR wide (20.55 mm instead of 23 mm for size 25). Only the rail
   head reaches WR. The block channel is an offset of the same outline.
2. RGW flange underside (S17 p.168). T1 is the roof of a local clearance pocket below each of the four outer holes. The
   recipes cut a land at H-T1 along the whole body. In the drawing the side face continues below the T step and a
   45 degree slope starts at about 0.6 H below the top face and ends 0.125 W further in, at H1.

## Out of scope

RGL, RGS and RGF body types and bottom-mounted T rails are refused. Stainless
codes, unsupported precision/preload combinations, unknown accessories and
more than 4 blocks per rail are refused with catalog-specific rules.
The special block or rail E has no printed dimensions and is refused. E2 and RC
special geometry is not modeled. No additional part types are claimed by the
design templates.

T is checked at both RGH side steps and at the full-width intercepts of the
RGW outer ledges. RGW T1 nominal thread depth remains a GAP. Side setback (1% of W) and RGW land span (0.125 W before the side setback) and slope run (0.125 W) are appearance, approximate from the catalog outline. W is the
full width above the step.

The measured p.166 rail outline is scaled to each size's printed WR and HR because no single size consistently matches the schematic proportions.
Rail waist, crown chamfers and base relief are appearance, approximate; profile.csv uses the size 25 envelope as a normalization frame, not a drawing-size claim.

### Real-reply regression and lower flange correction

The saved RGW end section has lower outer corners at (-34.66, 5.5) and
(34.30, 5.5) mm, respectively 6.071 and 5.809 mm from the catalog outline.
The next three separated worst samples are (-34.66, 6.52),
(-33.641, 5.5), and (34.30, 6.52), at 5.367, 5.333, and 5.106 mm.
All five belong to the lower flange underside. The corrected recipe anchors
a land at printed H-T1, followed inward by a slope to H1 with an approximate
run of 0.125 W; it keeps the upper printed T side step separate. The land
span is a provisional drawn-only reading of schematic S17 p.168, retained as a parameter so a better reading can replace it. T1 is required engagement material, so
the RGW-CC bores pass through for mounting from top or bottom. A bore may exit through both the land and the slope; its full rim must exit without a blind floor. No tolerance is increased.

Historical real-reply fixtures retain the failed RGW bore picks and missing
T1 datum failures explicitly; they are regression evidence, not a claim that
the corrected recipe has been built. New CI replies must verify the lower
rim picks and the changed outline before these historical failures can be
replaced. Standalone N uses measured block outer sides and the centered
printed WR datum; assemblies use both measured rail sides. Neither uses
the offset channel walls. Center opening depth is diagnostic: printed H
minus printed HR minus the drawn 0.3 mm clearance, which is not printed.

Reproduce the vector audit without Chromium:

```sh
python3 -m vendors.hiwin.rg.guideway.src.outline_audit "$CATALOG_PDF" RGW25CC RGH25CA RGR25R1000 > .lane/outline-audit.json
```
