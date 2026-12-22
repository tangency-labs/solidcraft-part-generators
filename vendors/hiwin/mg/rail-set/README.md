# HIWIN MG miniature rail sets

Version 0.1.8 draft: MGN7/9/12/15 rails with one to four C or H blocks.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), printed pp.78, 79, 81, 82, 85 and 88.
Every data row in `data/` cites its page. No manufacturer CAD or images are included.

SolidCraft builds the design from `parametric/mg-set/mg-set.recipe.json`. Python only
reads the catalog requirements and checks the inserted geometry.

## What is modeled

- Rail: width, height, counterbored mounting holes, pitch and end distance. Length from
  30 mm (p.79 Table 2-4-1) up to the p.85 single-rail maximum.
- Block: central body (L1), two end regions (L), mounting threads as nominal cylinders
  at B x C, lubrication bores (Gn, H2).
- Seal lips: a thin body on each end giving the printed L Max. The split is symmetric
  (derived) and the cross section is appearance, approximate.
- MGN15 grease nipple: printed projection G; its diameter is drawn-only (4.04 mm,
  measured from the p.88 side view; the model draws 4.17 mm) and appearance, approximate.
- Bolt caps (MGN12 and MGN15): printed diameter 6.15 and thickness 1.2, flush with the
  rail top. They have no model-number symbol, so they are an insert option
  (`caps`), not part of the ordering code. The printed cap diameter (6.15) is larger than
  the printed counterbore (6), so each cap body overlaps the rail by 0.075 mm on the
  radius; both are modeled as printed.

## Drawing overlay

The proof section is the rail's end face at x = 0 (the proof tool cuts the rail body), laid
over the rail's strokes in the p.88 end view. The ball grooves, chamfers and bottom notch
drawn there have no printed dimension and are not modeled, so the overlay is diagnostic.

## Ordering codes and rail length

The model number is p.78's non-interchangeable form. A single rail has no rails-per-axis
symbol, so a trailing `I` is refused like `II`. Light clearance ZF is offered with normal accuracy C only
(p.81 Table 2-4-6): ZF with H or P is refused. The supported fields and refusals are
listed in [the ordering-code grammar](../../../../docs/grammar.md#hiwinmgrail-set).
The design supports one to four blocks with 10 mm illustration spacing between them;
this spacing is a design limit, not a printed assembly dimension. Mounting holes follow p.85 Eq.2.4 with the
most holes that keep E at or above the table's Es (used as E-min). On a non-standard length
E can therefore exceed the recommended P/2.

## Not modeled

Ball raceways, chamfers, the cap taper, screws, seal detail, recirculation and helical
threads. Printed block and rail masses are declared gaps for that reason. Special
blocks and rails, multiple rails, accessories and MGW are refused. MGN2 and MGN3,
also listed in the p.88 table, are not part of this version.

This draft is not Checked. CI must generate the versioned checks and preview.
