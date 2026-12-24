# HIWIN MG miniature rail sets

Version 0.2.1: MGN7/9/12/15 and the wide MGW2/3/7/9/12/14/15 rails with one to four C or H blocks.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), printed pp.78, 79, 81, 82, 85, 88 and 89.
Every data row in `data/` cites its page. No manufacturer CAD or images are included.

SolidCraft builds MGN from `parametric/mg-set/mg-set.recipe.json` and MGW from
`parametric/mgw-set/mgw-set.recipe.json`. MGW is a second design because its rail has two hole rows from size 15 on, its
smallest blocks have two mounting holes instead of four and its end caps are drawn smaller; MGN parts in saved designs stay as they are. Python only
reads the catalog requirements and checks the inserted geometry.

## What is modeled: MGN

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

## What is modeled: MGW (p.89 table 2-4-19 (2))

| Size | Blocks | Mounting holes | Rail hole rows | Lubrication | Steel | Longest rail |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | C | 2-M2x1.3 | 1 | none printed | stainless only (M) | 250 |
| 3 | C, H | 2-M2 through | 1 | hole 0.5 | stainless only (M) | 250 |
| 7 | C, H | 4-M3x3 | 1 | hole 1.2 | both | 600 stainless, 2000 carbon |
| 9 | C, H | 4-M3x3 | 1 | hole 1.2 | both | 2000 |
| 12 | C, H | 4-M3x3.6 | 1 | hole 1.2 | both | 2000 |
| 14 | C, H | 4-M4x4.5 | 1 | nipple M3 | carbon only | 1800 |
| 15 | C, H | 4-M4x4.2 | 2, WB = 23 | nipple M3 | both | 2000 |

What each printed letter ends at (p.89 end and side views):

- H: rail base to block top. H1: rail base to block underside. N: left side of the block to the left side of the rail.
- W: outer sides of the steel body. B: between the two hole rows. B1: left side to the left hole row; on MGW2 and MGW3 to the
  single row on the center line. C: between the hole centers along the rail, centered on L1.
- L1: steel body. L: over the end caps; the lines end at the cap faces on MGW3 and MGW14 and at the screw heads on MGW2, MGW9
  and MGW15. L Max: over screws and seal lips (note 3). G: from the end of L to the nipple tip.
- H2: block top to the center of the lubrication hole or nipple. Gn: that hole. M x l: thread and depth from the block top.
- WR, HR: rail sides and rail base to top. WB: between the two rail hole rows (MGW15). D, h: counterbore. d: through hole.
  P: hole to hole. E: rail end to the first hole.

One-sided features, looking at the front end (the end with the nipple): the nipple is on the front end only; the side groove is on
the **left** wall. The front end is the x = 0 end of the rail and left is +Y.

Measured from the drawing; not printed dimensions (`data/mgw_drawn.csv`): the MGW2C, 3C, 9C, 14C and 15C views are drawn at one scale
to the printed W, H and L1.

- Side groove of the steel body: radius 0.4 mm, 0.2 mm deep, center 5.2 mm (MGW9) and 11.7 mm (MGW15) above the rail base.
- End cap outline: 0.05, 0.05, 0.25, 0.5 and 0.5 mm inside each side of the block for MGW2, 3, 9, 14 and 15, and lower than its top.
- Nipple width 4 mm (across flats).

Bolt caps for MGW12, 14 and 15 are 8.15 x 2.2 (p.82), the same insert option as for MGN.

Left out because the page does not say enough: MGW5 (in the model number and on p.85, but no dimensions on p.89); the side groove on
MGW2 and 3 (the end cap hides its depth), MGW7 and 12 (their view is drawn to MGW9) and MGW14 (a step is drawn instead).

Two hole counts on p.85 cannot be right: MGWR9 prints 350(14) and 500(19), but 14 holes at P = 30 need 390 mm between the outer holes
and 19 need 540 mm. L = (n-1)P + 2E with the printed P = 30 and E = 10 gives 12 and 17 holes; the rails are built that way.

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
blocks and rails, multiple rails and accessories are refused. The small groove in the left side wall of the
MGN block (p.88) is not modeled: the released shape is unchanged. MGN2 and MGN3,
also listed in the p.88 table, are not part of this version.

- MGN: the notch in the rail base (about 1 mm wide, 0.4 mm deep, p.88) is not modeled.
- MGN: the shallow recess of about 0.3 mm in the middle of the block top and the slightly lower end caps (p.88) are not modeled.
- MGW7, MGW9 and MGW12: the U-shaped slot drawn from the top around the lubrication port is not modeled.
- MGW2: the two small round features near the center of the end face are not modeled.
- The tap drill with its point, drawn below the thread of the block mounting holes on pp.88-89 without a size (not on MGW2 and MGW3), is not modeled: the holes end flat at the printed thread depth.

CI builds and checks every code; see [PROVENANCE.md](PROVENANCE.md) for the level.

## Omitted side details

MGN left-side wall groove, viewed from the front end, is omitted. The p.88 shared MGN7/9/12 view measures about 0.18 x 0.57, 0.21 x 0.66 and 0.28 x 0.90 mm (depth x height) when scaled to each printed W; these are alternative scales of one drawing, not three independently drawn sizes. The separate MGN15 view measures about 0.20 x 0.80 mm. Measured from the drawing; not printed dimensions.

These small asymmetric features may help distinguish the two sides, but the dimension page
does not identify them as reference-side marks. For mounting, p.16 section 1-11-5
identifies the block datum as the smooth ground surface D and the rail datum as
the side indicated by the arrow on the rail top. Do not select a datum from these omissions alone.
