# CRG dimension coverage

This is a specification inventory, not a successful model check. Values are in
`data/blocks.csv` and `data/rails.csv`; each row cites its printed page and source.
No drawing-only dimension or density has been established. No separate workbench
model was available; the comparison is with the inherited recipe.

| Component | Labels | Source | Current check |
| --- | --- | --- | --- |
| All block envelopes | H, H1, W, L | S183/S184/S185, pp.183–185 | Bounding-box dimensions and both X/Y end datums relative to mounting centers; built result awaits CI |
| Square mounting | nominal_M, tap_depth, B, C, B1 | S183/S184, pp.183–184 | Six cylinder axes/diameters and six face-distance probes; built result awaits CI |
| Remaining square block | N, L1, K1, K2, G, T, H2, H3 | S183/S184, pp.183–184 | GAP |
| Flange mounting | nominal_M, B, B1, C, C1 | S185, p.185 | Six nominal bore axes and diameters; outer rows use C, center row uses C1; built result awaits CI |
| Remaining flange block | N, L1, K1, K2, G, T, T1, H2, H3 | S185, p.185 | GAP |
| Block mass | block_kg | S183/S184/S185, pp.183–185 | GAP: no cited density or complete internals |
| Companion rail | WR, HR, HC, D, h, d, P, E | S183, p.183 | GAP: rail not modeled |
| Companion rail mass | rail_kg_m | S183, p.183 | GAP: rail not modeled; no cited density |

Companion-rail rows explicitly describe an absent companion component; they do
not claim that a block insertion contains a rail. HC includes the cover strip.
A GAP has no measured value and never counts as a pass. Missing or incorrect
measurements of the implemented block features remain failures.

Flange mounting-plane separation is now checked at six locations, including
C1 center-row positions, against H minus H1 (S185, p.185). This derived envelope
consistency check is not the printed T dimension or proof that each bore is
open through the body. The flange profile and T remain GAPs.

## Catalog codes

| Printed page | Source | Block codes |
| --- | --- | --- |
| 183 | S183 | CRGH15CA, CRGH20CA, CRGH20HA, CRGH25CA, CRGH25HA, CRGH30CA, CRGH30HA, CRGH35CA, CRGH35HA, CRGH45CA, CRGH45HA, CRGH55CA, CRGH55HA, CRGH65CA, CRGH65HA |
| 184 | S184 | CRGL15CA, CRGL20CA, CRGL20HA, CRGL25CA, CRGL25HA, CRGL30CA, CRGL30HA, CRGL35CA, CRGL35HA, CRGL45CA, CRGL45HA, CRGL55CA, CRGL55HA |
| 185 | S185 | CRGW15CC, CRGW20CC, CRGW20HC, CRGW25CC, CRGW25HC, CRGW30CC, CRGW30HC, CRGW35CC, CRGW35HC, CRGW45CC, CRGW45HC, CRGW55CC, CRGW55HC, CRGW65CC, CRGW65HC |

Each listed block has a ZA/P/+CS example in codes.txt. Rail sizes 15, 20, 25,
30, 35, 45, 55 and 65 have S183 rows. Rail and assembly codes remain refused.

## Still required

Rail/assembly grammar, length rules and recipes; remaining block and flange
geometry and independent probes; accessories and cover-strip fixtures; per-size
like-for-like DRAWINGS and overlays; two-axis scales and half-stroke uncertainty;
public proofs, built checks and preview. These are unfinished requirements,
not out-of-scope variants. No source conflict or back-solve is claimed.

## End jigs (printed p.186)

`data/end-jigs.csv` records all eight labels H3, HC, H2, N, N1, N2, B
and B1 for each of the eight sizes, separately for the standard plastic and
optional metal jig (S186). HC includes the cover strip, as footnote 1 states;
the superscript 1 is a footnote, not part of the label. These 128 printed
values produce 16 explicitly named GAP rows per block check. Neither jig
is modeled, so none of these rows is a measured pass. Repeated block labels
remain separate from jig labels. No jig code suffix is inferred from this
dimension table.

## Installation limits (printed p.182)

`data/installation.csv` records r1/r2 maximum mating-surface fillet radii,
rail-side shoulder E1, block-side shoulder E2 and clearance H1 for all eight
sizes (S182, table 2-10-21). These are 40 printed values. H1 is checked
independently against the measured bottom plane relative to the mounting
datum. The four mating-surface limits are explicit GAPs: no installation
surface exists in the block insertion. The maximum radii must not be used
as prescribed rounds on the block. No new geometry is inferred from them.

## Dust protection, printed p.179

`data/protection-lengths.csv` transcribes all 60 combinations in table 2-10-17:
15 size/load models times SS (standard), ZZ, DD and KK. Each has nominal L
and maximum L including screw heads and seal lips, cited to S179/p.179.
Standard nominal L is checked independently against the measured envelope
for all 43 block models. Maximum L remains a GAP because the recipe omits
those protruding parts. The optional configurations remain refused.

`data/protection-thickness.csv` records t1 (end seal, table 2-10-15) and t2
(scraper, table 2-10-16) for all eight sizes, cited to S179/p.179. Both remain
GAPs because those components are absent. No nominal length is substituted
for a printed maximum, and no absent seal thickness is counted as a pass.

The checker also emits six separate GAP rows for the ZZ, DD and KK nominal
and maximum lengths from table 2-10-17 (S179, printed p.179), for every
applicable block model. The standard block envelope cannot establish an
optional protection configuration's length. Each row retains its published
value and citation and has no measured value.
