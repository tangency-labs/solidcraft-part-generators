# HIWIN QW quiet wide-rail linear guideway

Source: HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-7, printed pages 117-130. This part is not made,
endorsed or checked by HIWIN. The spec-check results per SolidCraft version are in `checks/`.

## Ordering codes

| Kind | Form (p.120) | Example |
|---|---|---|
| Block | `QW`, `H`+size+`CA` or `W`+size+`CC`, preload Z0/ZA, accuracy C/H/P, optional `+ZZ`/`+DD`/`+KK` | `QWW35CCZAH+KK` |
| Rail with blocks | block model, block count, `R`, length, preload Z0/ZA/ZB, accuracy C/H/P/SP/UP, optional axis set (Roman numeral from II), `+ZZ`/`+DD`/`+KK`, `+RC` | `QWW27CC2R1600ZAPII+KK+RC` |

Sizes are 17, 21, 27 and 35. Standalone `WER` rails belong to `hiwin.we.guideway`;
this generator refuses them. Shared rail geometry and citations remain for blocks and assemblies.

Refused, with the rule named in the message: special blocks and rails (`E`), bottom-mounted rails (`T`, no hole
dimensions are printed), lengths outside 100-4000 mm (pp.121,128),
dust protection on a rail, `RC` on a block, `SP`/`UP`/`ZB` on interchangeable parts, and more blocks than fit on
the rail.

## What the model holds

- Rail: the drawn end section (bottom relief, chamfers, ball grooves) and the printed counterbored holes at pitch P,
  two rows WB apart, with equal end distances (p.128, Eq. 2.3). Where an end hole would touch or cross the end face, the rail gets
  one hole fewer and a note with its E, which is then above the P/2 of p.128.
- Block: the drawn end outline, the mounting holes (nominal diameter and square thread depth l; side height T and flange underside T1
  and a clearance for bolts from below on flange blocks), end-cap joints L1 apart, top ports (K1, except size 17), side screw holes (K2, H3) and the
  grease fitting stub (G, H2). Seen from the grease nipple end, only the left side wall steps in below T (-X of the
  model); the right one (+X) is flush with W/2, on flange blocks with a chamfer at the lower flange edge (drawn 1 mm on QWW35CC, 0.5 mm otherwise, the same
  as the top corners).
- Rail with blocks: the same two, with the blocks spaced by equal gaps. The spacing is a display choice.
  Assembly H and H1 are also checked relative to the measured rail base, so a displaced rail cannot
  pass solely because the block remains at its absolute design height.
- Flange blocks: only the steel body, L1 long, has the full width W; the end caps are narrower, as drawn on p.130.
- Center-row holes of QWW35CC: thread 8 mm deep, then a pocket of 11 mm diameter to 12 mm. Measured from the drawing on p.130;
  not printed dimensions.
- Protection options change the overall block length to the p.126 value.

Sections are read from the vector end views on pp.129-130 (`data/sections.csv`) and carry no dimension check. H35 is
scaled from the drawing it shares with H27, and W21 and W27 from the drawing they share with W35, piecewise between
printed dimensions. The clearance between rail and block, the grease fitting and side hole diameters, the top port recess diameter and depth, the bolt
clearance under the flange and the joint grooves are approximate.

Not modeled: seals and scrapers (p.125), reinforced caps, drill points.
The installation limits on p.127 describe the mating support, not this part.

The two end-face lube ports, under the grease nipple and the end plug, are not cut as bores. The page draws one side face of the block with its lube ports; the ports on the opposite side face are mirrored from it (approximate).
Drawn on pp.129-130 without a size and not modeled: the two cross-recessed screws in each end face, the plug opposite the grease nipple, and the chamfers at the mouths of the threads and the rail holes.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the newest shape
(`docs/designs.md`, "Shape revisions"). `qw-block` and `qw-assembly`:

- 1: as first released; the wide flange of QWW blocks runs over the whole length L, and both side walls step in below T.
- 2 (0.2.0): the wide flange ends with the steel body, L1; the end caps have the drawn width, and the side screw holes sit in them.
  Since 0.2.1 the revision also draws the side walls as pp.129-130 do: the step is on the left side only, seen from the grease
  nipple end, and the right wall is flush.

One correction is not tied to a revision. The center-row holes of QWW35CC had a thread 14 mm deep; since 0.2.0 it is 8 mm deep with a wider
pocket below. Those of QWW21CC and QWW27CC were 8 and 10 mm deep; since 0.2.3 they are 4.5 and 5.7 mm. A block saved earlier gets this
when its link is updated, because a screw chosen for the deeper hole bottoms out before it clamps. Check the length of the screws you chose for these holes.

## Declared gaps

- T is the top-to-side-step distance of the left wall, seen from the grease nipple end; the right wall has no step. T1 is top
  to flange underside. Neither is a blind hole depth.
- Outer flange holes pass through to T1; middle holes are blind. The table prints no flange hole depth. The middle holes of QWW35CC are
  measured from the drawing. Those of QWW21CC (4.5 mm) and QWW27CC (5.7 mm) are scaled from that drawing of size 35, the smallest result
  over its printed heights; they may differ from the real block, so check there.
- Square plain drill extension is approximate (6, 8, 9, and 12 mm total depth for sizes 17, 21, 27, and 35), separate from T and above the rail channel. Setback widths follow the drawing section coordinates, remain positive, and are not dimension-checked.
  Cylinder origins and split-face centroids alone do not establish the pocket height.
- No material density is printed, so block and rail masses are GAP rows.
- N is checked only on rail-with-blocks codes. L is not measurable under ZZ, DD or KK protection.

## Files

`data/` holds every number with its source and page. `src/tables.py` compiles the design tables from it
(`tools/tables`). `parametric/` has two designs: `qw-block` and `qw-assembly`. `src/check.py`
measures the built model from its faces and reads `data/` itself, never the design tables.

## Drawing overlays in the proof pages

The end views on pp.129-130 share artwork between sizes: H35 is drawn with the H27 view (ratio 0.80) and W21 and W27
with the W35 view (1.06 and 1.16). Their overlays therefore differ from the built outline, and the proof pages say
"NOT all matching: outline distance". The printed dimensions decide, not the overlay.

`src.proof.write_end_view(code, host, out, pdf)` writes a local end view with the catalog drawing behind it. It contains
catalog vectors: keep it local and never commit it.
