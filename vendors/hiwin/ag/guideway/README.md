# HIWIN AG angle linear guideway

Version 0.1.0 is an incomplete generator for the AG20H, AG25C/H and AG30C/H
matched perpendicular assemblies in HIWIN G99TE24-2410, printed pp.203–210.
The registered recipe creates rectangular rail envelopes with nominal bores
and counterbores, driven by the printed pitch and 20 mm end distances.
Blocks and mating interfaces remain unimplemented; this
package does not yet establish catalog conformity or a fit guarantee.

The reader covers the matched-assembly grammar on p.203 and standard rail
length rules on p.209. It refuses unsupported special E variants, accessories,
noncanonical matched-set Roman numerals and unsupported lengths. The AG30
1640/2040 entries conflict with the printed 1200 maximum and are refused.
Standalone block and rail ordering codes are not published in this chapter.
Native reader execution and insertion still need CI validation.

`data/dimensions.csv` records all applicable printed geometric labels on p.210;
`data/lengths.csv` records pitch, end distances and length limits on p.209.
Every row cites a source and printed page. The insertion tables are generated
from these records; the checker reads the source records independently.

`src/check.py` requests named body, face and edge inspections. Rail probes
measure envelopes, nominal bores, counterbores, depths, hole counts, centers,
pitches and end distances. Missing counterbore edge measurements fail the
printed depth requirement; they do not declare a GAP. Tilted or malformed
cylinder axes also fail. Block probes measure nominal mounting-hole
patterns on both perpendicular faces and depths from complete circular rims.
Block total length L is measured from its complete bounding box, independently
of core length L1. These extracted rows replace unavailable summary rows for
L, M, B, C and l;
individual hole failures remain visible. Other block dimensions remain failed
requirements until measured. Fixture tests verify the probes, not built parts.

Mass and density are not published in the supplied chapter and remain declared
GAPs. Bottom mounting refers to HG dimensions on p.204 and remains a GAP.
Seals, grease nipples, end caps, circulation and raceways are not modeled.
`src/proof.py` refuses drawing comparison until vector clips, stroke widths,
two-axis scales and like-for-like overlays have been verified for every size.
No drawn-only values have been inferred, tuned or back-solved.

Run `python3 -m vendors.hiwin.ag.guideway.src.package_audit` for the offline
package gate: reader depth, file sizes, parameter count, arithmetic references,
configuration targets, table-cell sizes, entry modules, reserved Rhai names
loops starting on their own lines, and the check module's top-level
`run_measure` import. This gate does not
validate geometry or replace native reader execution. CI supplies preview.png.
