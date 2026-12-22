# MISUMI shaft holders

`misumi.shf.shaft-holder` 0.1.3 models SHST T-shaped slit supports and SHWT
side-slit supports from the MISUMI 2019 US catalog, pages 307–308.
Catalog dimensions independently re-read by an AI review. Not made, endorsed or checked by MISUMI.

## Coverage

Standard SHST B/M/S/A/D finishes include selectable and configurable H heights;
wide BN/MN/SN/AN and dowel BK/MK/SK types accept printed selectable heights.
Standard SHWT B/M/S/A and H types and wide BN/MN/SN/AN types use page 308.
The independent tables define the available sizes and heights. H types accept
0.1 mm height increments within the printed range. There are no length options.

## Ordering codes

Type and D, then `-` and H, as the part number examples on pages 307 and 308 print them: `SHSTM8-25`,
`SHSTMH8-25.6`, `SHWTSN30-40`.

- Selectable types take a printed H, written as printed: `SHSTM8-25`, not `SHSTM8-25.0` or `SHSTM8-025`.
- H types take the printed range (p.307, p.308) with at most one decimal digit; a whole number needs none
  (`SHSTMH8-25` and `SHSTMH8-25.0` are the same height).
- Dowel types (K) take D 8 to 50 and no H printed in parentheses (p.307). They exist in B, M and S only.
- SHWT has no D (black anodize) and no dowel type (p.308).
- SolidCraft ignores case and one separator right after `SHST` or `SHWT`; the part number is always written
  without it.

Seven recipes cover standard, wide single-clamp, wide double-clamp and dowel
SHST supports and standard and wide single/double-clamp SHWT supports.
The supports have a shaft bore, slit, mounting holes, clamp clearance hole,
counterbore and nominal tapped-jaw envelope. Wide double-clamp supports have
four mounting holes. Dowel types include the printed underside locating hole.

## Checks

The checker independently reads `data/` and measures the envelope, bore,
mounting pattern, slit and clamp dimensions, and that the slit leaves no notch in the bottom of the bore. Material and finish selections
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

These printed types are refused as "valid type, not modeled", with their page: SHF (p.302), SHA (p.303),
SHTBT to SHTDTN (p.304 and p.305), SHTB to SHTSN (p.306), SHPT (p.309) and the clamp lever types SHSTBCL,
SHSTMCL and SHSTSCL (p.312).

Unclear in the catalog, so refused:

- p.303 names the black anodized cast support `SHAKD` in the type list and `SHAD` in the availability table.
- Pages 307 and 308 list no alterations, so any text after H is refused.

Economy E-/C- codes are refused. Suggested US replacements in the refusal
messages are unverified: the cited product-availability page is not available
in the local catalog evidence.
Unlisted sizes, unavailable heights and external alterations are refused.

## Changes

- **0.1.3, checker:** the check says on which side the clamp screw lies (counterbore on the right, tapped jaw on the left, as drawn on p.307;
  SHWT counterbore at the top), so a mirrored support fails. The part itself and the accepted codes did not change.
- **0.1.2, corrected:** the slit of the SHST types with D 5 or larger ends inside the bore, as drawn on p.307. Before, it reached the
  bottom of the bore and left a notch there, 0.04 to 0.13 mm deep. D 3 and D 4 keep the printed 4 mm deeper slit. No accepted code changed.
