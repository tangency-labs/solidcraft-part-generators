# MISUMI US linear shafts

Catalog shafts from the 2019 MISUMI US catalog, Shafts chapter. Type the ordering code, get the part.

| Family | Types | Ordering code | US pages |
| --- | --- | --- | --- |
| Straight | SFJ, SSFJ, PSFJ, PSSFJ, SFU, SSFU, PSFU, PSSFU, RSFJ, ZSFJ | `SFJ20-300`, options LKC, SC, FC-A, WFC-A-E | 202-203 |
| One end tapped | the above (not ZSFJ) + T | `SFJT12-60-M6` | 204-205 |
| One end tapped, wrench flats | + C | `SFJC12-200-M6-SC0` | 206-207 |
| Both ends tapped | + W | `SFJW12-200-M6-N8` | 208-209 |
| Both ends tapped, wrench flats | + Z | `SFJZ30-500-M8-N10-SC10` | 210-211 |
| One end stepped and tapped, wrench flats | SFPG, SSFPG, PSFPG, PSSFPG, RSFPG, SFPU, SSFPU, PSFPU, PSSFPU | `SFPG20-500-F25-P16-M10-SC10` | 248-249 |
| Both ends stepped and tapped, wrench flats | SFPH, SSFPH, PSFPH, PSSFPH, RSFPH, SFHU, SSFHU, PSFHU, PSSFHU | `SFPH20-400-F25-P16-M10-T20-SC10` | 252-253 |

Tapped and stepped shafts accept LKC. Economy E-/C- codes are refused, naming the standard US code where one is known.

How a code is written:

- The dashes of the printed key are required: `SFJ6-20`, not `SFJ620`. SolidCraft's templates ignore one extra separator in front of a
  number (`SFJ-6-20`) and read a length as a number (`020`, `20.0`), so the design still takes those spellings of the same part.
- Step values have no decimals and no leading zero (SC5, F10). L takes 0.1 mm steps with LKC only.
- Straight shafts take LKC and one flat option in any order, as p.203 prints `(LKC / SC...etc.)`. On C and Z types SC follows the
  thread and comes before LKC (keys on pp.207 and 211).
- Stepped types are ordered L-F-P-M[-T]-SC[-LKC] (pp.249 and 253).

## Coverage and gaps

- Geometry is along +X; the D portion starts at x = 0. Stepped ends stick out at negative x (F) and past L (T).
- Threads are cosmetic on a tap drill bore (nominal diameter minus the coarse pitch printed on pp.2409 and 2431, as a drill size; M2.6, M8 and M12 are within 0.05 of that). The thread depth is the printed M x 2.
- Pilot depth is a declared GAP even when its measurement is unavailable; no printed wall area is claimed.
- Pilot bore depth is assumed as min(2.5 x M, total length). The printed through-hole threshold does not specify a blind pilot depth. The drill point is flat. Both are appearance only.
- M2.6 has a pilot bore and no thread feature.
- End chamfers C and the step relief R are printed as upper bounds only and are not modeled.
- General tolerances are on p.198, outside the supplied pages. D and stepped P g6 diameter tolerances are declared GAP rows; geometry is nominal.
- FC/WFC depth is measured from each positive-Z planar face centroid to the nominal cylinder tangent. Stock datum rows verify the axis separately; selection uses the axial interval and plane normal, without filtering by the expected depth. Missing or ambiguous planes leave depth a declared GAP. Flat area, individual length and removed volume are checked separately.
- The catalog draws one schematic per family, not to scale along the axis. The proof overlays the end view only. When SC = 0 or A = 0 cuts a flat into the section, the dimension rows check W or D - h respectively; the schematic circle omits the cut and cannot establish a drawing match.

## Out of scope

- WSC: pp.203 and 209 print `WSC+W+l1+2<L`, but the drawings locate two flats with WSC and X. No replacement rule is inferred.
- Both-end tapped codes whose two pilot bores would meet.
- Valid catalog types that are not modeled (precision V types, f8 types, cross-drilled holes and others in `data/unmodelled.csv`).
- Alterations not listed above: RC, WRC, VC, WVC, KC, WKC (p.203); MD, ND, MSC, NSC, SX, FC, WFC, RC, WRC, KC and WKC on tapped
  shafts (pp.205-211); MD, SX, FC, WFC, LFC, RFC, RC, WRC, KC, WKC and WSC on stepped shafts (pp.249, 253); SC together with FC or WFC
  (p.203). Each is refused as not modeled.

### Unclear in the catalog, refused

- WSC, see above (pp.203, 209).
- ZSFJ with an alteration: p.202 sells it only in fixed lengths, and p.203 does not say whether its alterations apply to it.
- LKC in front of SC on C and Z types: the keys on pp.207 and 211 print SC first and do not say that the order is free.
- PSSFU is printed under both h5 and f8 in the p.202 size table; the type table on the same page gives it h5 and lists PSSFG as f8.
  PSSFU is read as h5, and PSSFG is refused as not modeled.

### Unclear in the catalog, accepted

- Pilot holes that end within 4 mm of the far end, or two that end within 8 mm of each other: pp.204, 208, 210, 248 and 252 say that
  they "may go through" (`Mx2.5+4`). The codes are offered; the model keeps the bores blind.

The D35 rows on pp.248 and 252 end their thread selection at M24. The 30 further right in those rows is the wrench flat width W, so
D35 with M30 is refused.

The recorded SolidCraft results are in `checks/`; `PROVENANCE.md` states the level that follows from them.

LKC checks preserve the ordered nominal length separately from the printed manufacturing
tolerance. The lower and upper manufacturing limits are declared GAP rows: a nominal
SolidCraft model cannot verify the manufactured tolerance.

For untapped shafts, the end-section proof also compares measured area with the
area derived from printed D and any end-face W or h cuts (US pp.202–203).
The proof also checks both centroid coordinates relative to the shaft axis.
For an end set screw flat, the removed circular segment shifts the vertical
centroid away from the cut; symmetric wrench cuts leave it at zero. These
checks detect misplaced material even when the spans and area agree. All are
derived nominal checks, not published area, centroid or mass values. Tapped
and stepped sections need separate bore and shoulder treatment.

Reader parity can be checked in CI with `tools/parity vendors/misumi/sfj/shaft`.
The code maker includes every registered sample and probes each printed straight
shaft length limit, LKC increments, duplicate alterations and unsupported options.
Its expected feature controls come from the independent catalog reader, including
both end taps, individual pilot depths, steps and each set screw flat location.
It does not read the packaged design tables. This check requires SolidCraft and
has not been run locally; passing offline code generation does not prove Rhai
acceptance or geometry.

## Checks

The 196 valid examples cover every ordering type, printed family size, recipe configuration row, modeled option and type length endpoints. The 86 refused examples carry the message that the checker and the code readers both give; `tests/test_sfj_offered_codes.py` runs the readers offline and compares them with the checker at every printed limit. Offline tests enumerate printed straight type/size boundaries and fixed stock lengths, as well as tapped and stepped selections. Geometry verification runs in CI; SolidCraft check records exist for the valid examples; those of the newer refused examples are added by the next CI run. No mass or density is assumed.

The right pilot can start at the same X coordinate as the exterior step when
its assumed depth equals T (for example, P11/M6/T15). The checker uses the
innermost coaxial cylinder at that start, then checks its diameter independently.
For M6 the pilot is 5 mm in diameter and 15 mm deep; P11 leaves 3 mm of radial
wall. SC10 locates the wrench flats in the D portion, not on the right step.
A missing pilot still fails the diameter row.

Version 0.1.2: a code that lacks one hyphen is refused with the code it stands for (`SFJ20300: did you mean SFJ20-300?`), in the same
words from SolidCraft and the checker. No accepted code changed.

Version 0.1.4: the check says where each SC, FC and WFC flat lies from the left end and on which side it is cut, as drawn on p.203, so a
mirrored shaft fails. The part itself and the accepted codes did not change.
