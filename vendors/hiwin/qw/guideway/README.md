# HIWIN QW quiet wide-rail linear guideway

Source: HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-7, printed pages 117-130. This part is not made,
endorsed or checked by HIWIN. It has no SolidCraft check results yet, so it is not Checked.

## Ordering codes

| Kind | Form (p.120) | Example |
|---|---|---|
| Rail | `QWR`, size, `R`, length, accuracy C/H/P, optional `+RC` | `QWR27R220H` |
| Block | `QW`, `H`+size+`CA` or `W`+size+`CC`, preload Z0/ZA, accuracy C/H/P, optional `+ZZ`/`+DD`/`+KK` | `QWW35CCZAH+KK` |
| Rail with blocks | block model, block count, `R`, length, preload Z0/ZA/ZB, accuracy C/H/P/SP/UP, optional axis set II-X, `+ZZ`/`+DD`/`+KK`, `+RC` | `QWW27CC2R1600ZAPII+KK+RC` |

Sizes are 17, 21, 27 and 35. Standalone `WER` rails belong to `hiwin.we.guideway`;
this generator refuses them. Shared rail geometry and citations remain for blocks and assemblies.

Refused, with the rule named in the message: special blocks and rails (`E`), bottom-mounted rails (`T`, no hole
dimensions are printed), lengths outside 100-4000 mm (pp.121,128), lengths whose end hole would break out of the rail,
dust protection on a rail, `RC` on a block, `SP`/`UP`/`ZB` on interchangeable parts, and more blocks than fit on
the rail.

## What the model holds

- Rail: the drawn end section (bottom relief, chamfers, ball grooves) and the printed counterbored holes at pitch P,
  two rows WB apart, with equal end distances (p.128, Eq. 2.3).
- Block: the drawn end outline, the mounting holes (thread diameter and depth, drawn hole depth; flange thickness T1
  and a clearance for bolts from below on flange blocks), end-cap joints L1 apart, side screw holes (K2, H3) and the
  grease fitting stub (G, H2).
- Rail with blocks: the same two, with the blocks spaced by equal gaps. The spacing is a display choice.
  Assembly H and H1 are also checked relative to the measured rail base, so a displaced rail cannot
  pass solely because the block remains at its absolute design height.
- Protection options change the overall block length to the p.126 value.

Sections are read from the vector end views on pp.129-130 (`data/sections.csv`) and carry no dimension check. H35 is
scaled from the drawing it shares with H27, and W21 and W27 from the drawing they share with W35, piecewise between
printed dimensions. The clearance between rail and block, the grease fitting and side hole diameters, the bolt
clearance under the flange and the joint grooves are approximate.

Not modeled: seals and scrapers (p.125), the optional top lubrication recess (p.124), reinforced caps, drill points.
The installation limits on p.127 describe the mating support, not this part.

## Declared conflicts and gaps

- Four printed K1 values do not fit the other lengths in their own table row, (L1 - C) / 2 + K2. The model follows L1, C and
  K2, and every K1 row of these blocks is shown as CONFLICT (`data/conflicts.csv`):

  | Block | K1 printed (G99TE24-2410, pp.129-130) | K1 from L1, C and K2 |
  |---|---|---|
  | QWH21CA | 14.68 | 15.00 |
  | QWH35CA | 21.50 | 22.00 |
  | QWW21CC | 9.68 | 10.00 |
  | QWW35CC | 16.50 | 17.00 |

  Other HIWIN editions do not resolve it. The 2013 English edition (G99TE17-1306, size 35 compared) and the 2020 German edition
  print the same L1, C and K2; they print the same K1 except for QWW35CC, where they print 21.5, which does not fit either.
- T1 flange thickness (S130 p.130) remains a GAP when the reported faces do not establish the access ceiling.
  Cylinder origins and split-face centroids alone do not establish the pocket height.
- No material density is printed, so block and rail masses are GAP rows.
- N is checked only on rail-with-blocks codes. L is not measurable under ZZ, DD or KK protection.

## Files

`data/` holds every number with its source and page. `src/tables.py` compiles the design tables from it
(`tools/tables`). `parametric/` has three designs: `qw-guideway` (rail), `qw-block` and `qw-assembly`. `src/check.py`
measures the built model from its faces and reads `data/` itself, never the design tables.

## Diagnostic drawing overlays

Each size has a cited end-view clip. The overlay plane is the first block end face: the proof
engine selects existing boundary edges and cannot generate an interior slice. Assembly body
selection remains unresolved because the shared proof build records only the first body.
Standalone block and rail overlays are still outstanding. These hooks do not establish a
verified assembly outline; CI must validate the selected edges before a proof can be claimed.

Audit all eight view scales from the supplied local single-page PDFs with
`python3 -m vendors.hiwin.qw.guideway.src.proof <pages-directory>`.
This runs only `tools/proof strokes`; it does not build or validate geometry.
At the printed W/H scales, the x/y ratios are H17 1.00000, H21 0.99998,
H27 0.99997, H35 0.80368, W17 0.99998, W21 1.05881, W27 1.15713,
and W35 0.99999. Reused artwork is distorted at the target size. The proof
retains isotropic scaling and reports this distortion; these diagnostic
views must not be presented as matched outlines or used to tune dimensions.

For local CI diagnostics after insertion, `src.proof.component_sections(code,
host, out)` captures named rail and block bodies, including every patterned
block. It selects each end plane from that body's measured bounds, excludes
nipples, and rejects missing, duplicate, open or invalid bodies. The returned
sections retain their individual planes and are diagnostic only: they are not
a combined assembly section or a match to the assembly artwork. The shared
`tools/proof` path still uses its first-body capture; it does not call this helper.

## Local end-view diagnostics

After insertion, `src.proof.write_end_view(code, host, out, pdf)` can write a
local SVG using the full catalog PDF and the measured component end faces.
It selects Rail and the first Block by name, preserving X/Z positions and
projecting away their different Y positions. Additional blocks are excluded.
This is a projected end view, not a common section. The SVG contains catalog
vectors: keep it local, never commit or publish it. Standalone parts and
option-specific artwork are refused. The shared public proof path still needs
component selection and validated like-for-like source outlines; this helper
does not establish a validated proof or remove any checker GAP.
