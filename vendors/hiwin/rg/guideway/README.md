# HIWIN RG roller type linear guideway

`hiwin.rg.guideway` 0.1.3 builds catalog envelope models of RGR rails,
RGH-CA/HA square blocks and RGW-CC/HC flange blocks, alone or on a rail.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), pp.152-168.
Status: independent AI re-read of every dimension row, not reviewed by a person. Not made, endorsed or checked by HIWIN.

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

Block mass, rail mass, rail mounting bolts and drawing overlays remain
declared GAPs. No density is assumed. The two center nominal M bores of RGW
open into the rail channel (p.168 end view). Center thread depth and the wider
lower bore diameter are not printed and remain GAPs; the wider lower bore is
omitted. RGH p.166 labels all six blind holes 6-M×l; all six have the printed
depth l.

End-component transverse envelopes, grease fitting shapes, port diameters and
depths and the block spacing are appearance, approximate. Seals, roller
block raceways and thread helices are not modeled.

## Shapes read from the drawings

The end views on pp.166 and 168 are drawn to scale as size 35. These shapes
have no printed dimension of their own and are measured there:

- Rail outline (`data/profile.csv`, p.166, to 0.244 mm). WR is the width at
  the rail base; the head is equally wide. Other sizes scale the outline to
  their printed WR and HR, so their chamfers, waist and flanks are approximate.
- RGW underside slope (`data/underside.csv`, p.168): 45 degrees, from the side
  face 0.125 W above H1 down to the underside at H1, to 0.003 W.
- RGW pockets (p.168): one below each of the four outer holes. The printed T1 is
  the roof. The pocket is 1.4 times the nominal thread diameter wide (to 0.027
  times it), round and coaxial with the hole at its inner end, and open through
  the side face and the underside.

The channel of the block and of its end pieces keeps 0.3 mm to the rail
everywhere. The end seal hides the channel in the drawing, so this clearance is
a modeling choice. The checker measures the base width, the clearance, the
slope and every pocket.

The side step at the printed T is modeled on both sides, 0.01 W deep. The
drawings show it on one side only, about 0.005 W deep.

## Out of scope

RGL, RGS and RGF body types and bottom-mounted T rails are refused. Stainless
codes, unsupported precision/preload combinations, unknown accessories and
more than 4 blocks per rail are refused with catalog-specific rules.
The special block or rail E has no printed dimensions and is refused. E2 and RC
special geometry is not modeled. No additional part types are claimed by the
design templates.

T is checked at the side step on both sides. W is the full width above the
step.

### Saved replies

`tests/fixtures/rg_real_replies.json` holds measurements of parts built from
version 0.1.1, whose rail base was 0.893 WR wide and whose RGW underside had one
flat land at H-T1 along the body. The tests keep them as evidence that the
checker reports those shapes; they do not show the current recipes. Standalone N
uses measured block outer sides and the centered printed WR datum; assemblies
use both measured rail sides. Neither uses the offset channel walls. Center
opening depth is diagnostic: printed H minus printed HR minus the 0.3 mm
clearance.

Reproduce the vector audit without Chromium:

```sh
python3 -m vendors.hiwin.rg.guideway.src.outline_audit "$CATALOG_PDF" RGW25CC RGH25CA RGR25R1000 > .lane/outline-audit.json
```
