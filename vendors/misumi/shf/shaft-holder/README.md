# MISUMI shaft holders

`misumi.shf.shaft-holder` 0.1.0 models SHST T-shaped slit supports and SHWT
side-slit supports from the MISUMI 2019 US catalog, pages 307–308.
Catalog dimensions independently re-read; geometry checks remain pending. Not made, endorsed or checked by MISUMI.

## Coverage

Standard SHST B/M/S/A/D finishes include selectable and configurable H heights;
wide BN/MN/SN/AN and dowel BK/MK/SK types accept printed selectable heights.
Standard SHWT B/M/S/A and H types and wide BN/MN/SN/AN types use page 308.
The independent tables define the available sizes and heights. H types accept
0.1 mm height increments within the printed range. There are no length options.

Seven recipes cover standard, wide single-clamp, wide double-clamp and dowel
SHST supports and standard and wide single/double-clamp SHWT supports.
The supports have a shaft bore, slit, mounting holes, clamp clearance hole,
counterbore and nominal tapped-jaw envelope. Wide double-clamp supports have
four mounting holes. Dowel types include the printed underside locating hole.

## Checks

The checker independently reads `data/` and measures the envelope, bore,
mounting pattern, slit and clamp dimensions. Material and finish selections
are declared GAP rows: geometry cannot verify an alloy or coating. No mass
or density is assumed. Through tapped-jaw extents remain GAPs; SHWT blind
depths extending below stock have no blind floor and remain GAPs.

`codes.txt` is a deterministic representative geometry sample. Offline tests
compare the reader-table mirror and checker over every printed ordering
combination and every 0.1 mm configurable height, without building geometry.
Geometry checks, public proof rendering and the preview remain to be run in CI
or on a machine with SolidCraft. Proof hooks use the catalog front schematics;
scale ratio and half-stroke uncertainty are reported for each requested size.

## Gaps and out of scope

Thread helix, thread minor diameter, hardware, surface roughness and
manufacturing tolerances are not modeled. Nominal thread envelopes do not
establish thread fit. Catalog schematics do not independently prove every
undimensioned profile feature.

SHA precision-cast supports, SHF, SHT and SHPT supports are not modeled and
are refused. Economy E-/C- codes are refused. Suggested US replacements in the refusal
messages are unverified: the cited product-availability page is not available
in the local catalog evidence.
Unlisted sizes, unavailable heights and external alterations are refused.
