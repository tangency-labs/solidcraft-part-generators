---
name: prove-a-part
description: Add one part (one profile, one size series) to solidcraft-part-generators as a SolidCraft design a user inserts by ordering code, and prove it matches its public source - pick the source, author the design and its recipe in SolidCraft, write the code reader and the checker, run tools/proof, and open a one-part pull request with the proof summary. Use when asked to add, model, check or prove a catalog part.
---

# Prove a part

This skill is for any contributor's AI agent. It takes **one part** from "the maker sells it" to "a pull request a maintainer can
check in two minutes". Read `CONTRIBUTING.md` ("What counts as correct") and `AGENTS.md` first: they win if this file disagrees.

One part per pull request. "One part" means one profile or one size of one generator, for example the MISUMI 5-series 2020
extrusion. It doesn't mean a whole catalog page.

## 0. What a generator is

A generator is a **SolidCraft design you insert**: type the ordering code, get the part. It has four pieces:

| Piece | File | Who runs it |
|---|---|---|
| The design | `parametric/<design>/<design>.recipe.json`: the SolidCraft command list that makes the parametric model (sketches, features, parameters, the configuration table) | SolidCraft (`tools/model` builds `<design>.sc` from it; the `.sc` is never committed) |
| The code reader | `parametric/<design>/generator.toml` (code template, parameters, rows) and `generator.rhai`, reading `tables/*.csv` | SolidCraft (`generator.parse`, `generator.insert`) |
| The sources | `data/*.csv` (every number, with its page) and `sources.toml` | everyone |
| The checker | `src/` in Python: its own reading of the code (`parse`), the spec check (`check.py`), camera views (`shots.py`), proof hooks (`proof.py`) | `tools/check`, `tools/proof` |

The Python never builds the part. It checks the part SolidCraft made against the catalog tables, independently of the design.

**One design or several.** One design covers every shape its configuration table can drive: a sketch per profile, features
switched on by row or by parameter. When a shape needs a different topology that no row of the design can reach (1-slot against
2-slot profiles, say), add a second design folder next to the first, with its own recipe and code reader. Each code reader
accepts only its own codes; for any ordering code exactly one design accepts it, and that design plus its row and parameter
values is the part. `tools/check` fails if two designs accept the same code.

## 1. Pick the part and its source

1. Open an issue first if the generator or the manufacturer is new (`CONTRIBUTING.md`, "Open an issue first").
2. Find the best **public** source, in this order:
   1. The maker's CAD model. Use it only if its licence allows comparing against it. MISUMI's never does, so MISUMI parts use
      the catalog.
   2. The maker's drawing, datasheet or catalog page.
   3. The standard the part is made to.
   4. A reseller's page, only when nothing above publishes the number.
3. Write the source in the generator's `sources.toml`: catalog name, edition, URL and page. Download nothing into the
   repository: `tools/proof fetch <URL>` puts the PDF in `.proof/sources/` (git-ignored) and prints its page count. One PDF can
   hold two catalog pages (MISUMI's `p2_529.pdf` is the spread 2-529 / 2-530, page index 0): the page index picks the PDF page,
   the clip picks the drawing on it, and `sources.toml` names the catalog page the number is printed on.
4. Check the licence once more before you compare against any maker CAD. If in doubt, don't compare.
5. A page a task or a note points to may not exist (HTTP 404 for every number you try). Cite the page that does (an older edition's
   table), record the numbers you tried in `sources.toml`, and say in `not_guaranteed` that no page of the newer edition confirms it.
6. A generator that cites two catalog **editions** names the edition wherever a page is named: the part text, the table's `page`
   column ("2019 (US) p.2688"), the checker rows. Keep one map from source id to edition (`EDITION` in `src/profiles.py`) and
   let every reader print from it. The same goes for a feature printed on a different page than the profile's own (the Slot Bottom
   Details): map the profile's source to where that feature is printed (`GROOVE_SRC`).

## 2. Sort every feature into a tier

1. **Printed** (`sources.toml` status `labelled` / `published`): a number on the drawing or in a table. The model must match it.
2. **Drawn, not dimensioned** (`measured`): measure it from the drawing at the drawing's own scale. `tools/proof strokes <pdf>
   <page> <clip>` lists the line widths in a clip; `tools/proof strokes <pdf> <page> <clip> --dump <outline width> --size W,H`
   prints the outline's segments in mm at the printed scale, centred: read every tier-2 value from those numbers. Drawings
   also draw straight walls as cubic `c` segments whose control points lie on the chord: treat those as lines. Mark it "measured from the drawing; not a printed dimension" in `sources.toml`, in `generator.toml`
   `not_guaranteed`, and in the part's description text.
3. **Not shown** (`approximate`): a reasonable shape, or leave it out. Name it "(appearance, approximate)" and list it in
   `not_guaranteed`.

**Constants the source does not print** (density is the usual one) are set **per stated material**, in this order:
1. the value the maker prints, on any page of the same catalog, cited;
2. else one value back-solved from **that material's own** printed figures (for density: printed mass per metre / printed sectional
   area, each with half a unit of its last digit, intersected over every profile whose table row lists a type of that material).
   Use printed figures on both sides, never our model's, so the mass row stays a real check of our area;
3. else, when that range is wider than 1 % either way (a one-decimal mass), the alloy's published nominal value from a named public
   source (a standard, or a producer's data sheet when the standard is paywalled), cited.

Never another alloy's value, and never the value that makes a row pass. Say which branch was used wherever the value appears.
In `data/types.csv` an **empty `profiles` cell means every profile**: a new profile would be pooled silently into an older
profile's types and density. Give each row an explicit profile list, and a separate `data/materials.csv` group when the stated
material string differs (`A6N01SS-T5` against `A6N01SS-T5 or 6005A-T5`).
When the printed figures of one material do not meet, stop and report: that is a source conflict (below), not a density.

**When the source contradicts itself.** Sometimes no shape with the printed dimensions has the printed area (or mass) and the
printed moments at once. Show it with numbers anyone can redo before claiming it: for an area excess dA with moments in band, find
the material nearest the centroid (radius r0); removing dA anywhere lowers Ix + Iy by at least dA * r0^2, so compare that with the
drop the printed moments allow. Also sweep each drawn-only feature: how much it would have to change to close the area, and what
that does to the moments. Never "fix" it by moving a printed dimension, and a drawn-only one only by the ruling below. If it holds, declare it in `data/conflicts.csv` (profile,
row, why, source, page) and have the checker use `Rows.conflict`: the row shows as CONFLICT, is not counted as a pass, and FAILS if
the value ever comes inside its band. Leave that profile out of any back-solve that uses the conflicting figure, put the argument
in the proof notes, and mark the part text. A conflict between printed dimensions (not just a printed total) stops the work:
report it to the reviewer.

**Ruling (D): a printed total (area, a moment) that the section built from printed and drawn-only dimensions misses.** Do these in order
and stop at the first that closes it:
1. **Re-measure the drawn-only dimensions at higher precision** from the vector outline (`tools/proof strokes ... --dump`, or the path
   vertices through `pypdf`, never PyMuPDF), 0.001 mm, not a value rounded to 0.01 or to a neighbouring profile's. Several drawn-only
   values that the printed ones tie together (a 45 degree flank closing on the printed cavity and depth) are ONE dimension.
2. **If that does not close it, back-solve ONE drawn-only dimension from the printed value**, only within that dimension's
   measurement uncertainty u, stated (for example half the drawing's line width at its scale in mm). Check that the other printed
   table values (the other moment, the mass) stay in their bands. `sources.toml` and the proof say so in words:
   "drawn-only X back-solved from printed area, within the drawing's uncertainty (+-u)", with the drawn reading and the shift.
3. **Only if the change needed exceeds u** is it a declared source conflict (above), with the evidence.
4. Never touch a printed dimension, and a conflict between printed dimensions stops the work (above).
When a printed number disagrees with its own page's section drawing in a small way (a printed 120 degree groove against a drawn 90
degrees, a difference of about a line width), printed beats drawn: use the printed value, write both numbers in `sources.toml` and the
proof notes, and say so in the report. It is not a stop. A printed total that misses by less than the checker's band but more than
its own rounding (a moment 1 % out) is no conflict either: write the numbers and the argument in `sources.toml` and the proof notes.

**Ruling (E): a value that several profiles of a series share is defined once, and a back-solve may never move it for one profile alone**
(solidcraft for the owner, 2026-12-08, on top of ruling (D)). Ruling (D) lets you back-solve ONE drawn-only dimension of a profile; if that
dimension is also on the profile's siblings, you have just given one profile its own copy of a number the series prints or draws
identically. So:
1. **Define a shared value once**: what the catalog marks "common to all series" and anything drawn identically across the profiles of
   a series goes in ONE series table (here `data/series-common.csv`: value, source and page, the profiles it applies to, the profile
   fields it fills), and every profile reads it. The profile table holds only what is the profile's own, and the loader refuses a profile
   row that still carries a value for a shared column. Audit the profile table for columns whose values repeat across profiles before and
   after every back-solve.
2. **A back-solve may never move a shared value for one profile alone.** Do one of: (a) fit it jointly for every profile that shares it,
   within u; (b) back-solve a drawn dimension that is genuinely the profile's own; (c) declare a CONFLICT for that profile.
3. **Two profiles needing a shared value to move in opposite directions is evidence the error is not in that value.** Say so in the
   proof, and use (b) or (c). Sweep each shared drawn-only dimension on every profile that has it (how far, which way, to the printed
   value and to the nearer edge of the band) and put the table in the notes; also run a systematic-cause test (apply each candidate
   cause, a groove angle, the tip rounds, the corners, to all profiles at once: if the gaps have both signs, no single cause explains
   them).
4. **The checker fails if two profiles of a series carry different values for a dimension listed as shared** (compare the loaded
   profiles field by field against the series table), and a unit test builds one such profile and expects the failure.
Worked example (HFS5 extrusions, generator 0.8.0): the web between a slot flank and the cavity flank is printed 1.5 on the 4040 and drawn
1.500 on the 4060 and 4080, but ruling (D) had back-solved it to 1.576 on the 4060 and 1.453 on the 4080 (each inside u = 0.209 mm). At the
shared 1.5 the 4060 is -0.77 % in area and the 4080 +0.38 %: opposite directions, so the web was not the error. Likewise the 2020's slot
floor had been back-solved to 2.90 against 2.94 on the six other profiles; the floor keeps the 2020's area in band only at 2.920 or less
and the 2060 and 2080's only at 2.932 or more, so no joint value exists. The back-solves were removed, the three areas (2020, 4060, 4080)
became declared conflicts (moments per row: `moment_smaller`, `moment_larger`, `moments` in `data/conflicts.csv`), and the argument for
each says what the declaration rests on (for the 2020, whose moments agree, not the centroid-distance bound that carries the 4040).

**A new series is its own series: it gets its own shared rows, and every place that assumed "the" series must be found** (HFS6-3030, generator 0.11.0).
The first profile of a second series meets each of these, so do them before the first build:
1. **A shared row with an empty `applies` means every profile, so the new series would silently read the old series' numbers** (or fail with
   "filled twice"). Give every row of the first series an explicit `applies` list, write the new series' own rows (name them `<field>6`, source
   and page of the new page, never a copied value), and keep the test that no row has an empty `applies` and that a row for every profile is
   refused for the new profile (`tests/test_hfs_6series.py`).
2. **Bores of two diameters.** The shared `bore_d` is the diameter of the tapped bore, not of every bore: a bore written `x:y` takes it, one
   written `x:y:d` keeps its own (the 3030's four O4.2 corner holes beside the O6.8 centre bore), and the accessor reads the tapped bores only.
3. **A round that is the series' own is named, not typed again.** In `data/shape.csv` the word `corner_r` in the `r` column is the series' outer
   corner round; `free.read_shape` refuses it when no corner round is given.
4. **A series with no slot-floor groove** (the 2014 6 series page prints none and draws a straight floor) takes `groove_d`, `groove_w` and
   `groove_angle` = 0 in its shared rows. Every place that prints a groove must test for it: the code reader's `groove_sentence`
   (`num(angle) > 0`), the checker's groove rows, the proof's rows and notes. A 0 groove is a flat floor, never a groove of depth 0 to be checked.
5. **Routing.** Each design's reader refuses a code of a series it draws no profile of, so the other design judges it and gives the message
   (`foreign()`); the derived tables are per series (`types5`, `types6`, `profiles5`, `profiles6`, `not_yet5`, `not_yet6`), an empty list is
   written as an empty cell and read with `nonempty(...)`. The valid sizes and types of the new page that are not drawn go in `NOT_YET` and
   `OTHER_TYPES` (one line each in the README and the report: what was left out and why), and the parity code maker and `tests/test_routing.py`
   mirror every rule.
6. **The part text is written in two places** (`src/ext.py`, `describe_part`) and a section's own sentence about what is drawn and not printed is
   data: `ext.FREE_NOTES` goes into `sections.csv` (`part_note`) through `tools/tables`, so the reader and the checker cannot drift.
7. **A page of an already stated material and edition joins the plain density group** (the 3030 pooled with the 2040: `materials.csv`
   `fitted_from` lists it, the test compares it with `density()`); a page of another edition gets its own `<material> [<source id>]` row.
8. **The proof hook's windows were sized for the first series** (`_slot` read only |x| < 7 and a depth of 6.5): size them from the section
   (`depth + 0.5`, `cavity / 2 + 1`), keep the old values for the old profiles, and give the new profile its own drawing clip.
9. **The recipe is extended by a script that writes the new sketch with the same segment writer as the old ones** (check it first by regenerating
   an existing sketch and comparing: both must be equal), then the script's result is committed; thread picks use `faces` +
   `single_face_selection` on the tapped bore wall (`[x, bx + d/2, by]`), and every old row suppresses the new features.
10. **A reader's expression may nest only about four calls deep** (SolidCraft: 16 levels inside a function, 32 at top level; each open call argument costs
   about four). `pylist(sorted_list(nonempty(split_bar(param("x")))))` made every code of both designs fail to parse. Put a lookup in a helper
   (`plist(name)`), build lists with `+=` statements, and run `python -m unittest discover tests` (`tests/test_rhai_depth.py`, `runtime/rhai_depth.py`
   estimates the nesting of every reader offline).
11. **A design's `name` (in `parametric/<design>/generator.toml`) is 1 to 128 characters** or SolidCraft refuses the whole package ("`name` is 1 to 128
   characters") and every code of that design fails. Adding a series to a name pushed it to 129. Keep names short; `tests/test_package_names.py` checks
   every generator.toml.
12. **A cell that is empty for the new profile breaks the reader on every code of it** (`no function to_float (())`: the 3030 had no wrench hole
   distances because it models no wrench hole). Read numbers with `tnum(table, row, column)`, which names the missing cell, read a column only
   under the guard that makes it exist, and keep `tests/test_reader_columns.py` true: every number the reader reads is present in every row
   (its GUARDED list mirrors the reader's guards).

**Changing a number later (a data/ edit) touches more than data/.** The recipe's `config.row` values and its parameter defaults are
typed in, not read from `data/profiles.csv`, and an old profile's sketch may carry literals (the 2020's groove was +-0.3 / 0.3
while the newer sketches used `groove_w` / `groove_d`): `tools/tables` does not reach them, and a job built on the old section fails
every code on the area, volume and feature rows. `tools/row-check <folder>` compares every row value with `data/` (a new parameter
needs a line in `runtime/row_maps/<id>.toml`). Where the page prints a mass, `tools/mass-compare <folder>` is a second look at the
shape: read every line over its limit before the review (`docs/review.md`, "The printed mass"). For literals in sketches, grep the recipe for the old number, make the sketch read
the parameter, and smoke-test one code per profile on a worker (`tools/check <folder> --code <CODE>`, a few minutes) before the full job. The part
text is written in two places (`src/ext.py` and the code reader's `describe_part`): change both, and keep each function of the
reader shallow (SolidCraft refuses expressions nested more than 16 deep inside a function).

Every number of every tier is a row in `data/*.csv` with a source id and page. The design's `tables/*.csv` are written from
those rows by `tools/tables` (through the generator's `src/tables.py`; never typed by hand, and CI fails when they drift), so
the code reader and the checker read the same catalog numbers.

## 3. Author the design in SolidCraft

Build the parametric model **in SolidCraft**, with its own commands: over MCP, in the app window, or as a command list you run
with `solidcraft-cli run`. Never hand-write geometry in Python and never edit a `.sc` file by hand. To look up a command and its
parameters, run `solidcraft-cli commands` (every command) and `solidcraft-cli skill solidcraft-modeling reference.md` (sketch
ids, expressions, units) where SolidCraft is installed. Sketch curve ids count each kind from 1 within the sketch, and
`sketch.fillet` makes arcs too, so arcs you draw after a fillet are numbered after its arcs.

1. Make every catalog number a **parameter** (`parameters.add`), and drive sketches and features from parameters, not
   literals. Name features after what they are (`Profile2020`, `TapLeft`): the configuration rules and the checker refer to
   them by name.
2. One configuration **row** per shape the code can select (one per profile), with **rules** that set parameters and switch
   features on or off (`config.row`, `config.rule`; rules name features by their names).
3. Keep the part at the origin, along the axis the checker expects, as one body named after the shape.
4. Save the recipe as `parametric/<design>/<design>.recipe.json` (`{"commands": [...]}`):
   - If you wrote the commands yourself, that list *is* the recipe.
   - If you worked in the app or over MCP, save the design and run `tools/model --from my.sc parametric/<design>/`.
     It exports the design history with `solidcraft-cli script`. SolidCraft's export leaves out the configuration table, so
     the tool keeps the `config.*` commands from the recipe already there. Write those by hand the first time.
5. `tools/model <generator folder>` builds `<design>.sc` from the recipe. Open it in SolidCraft and look at it.

### Adding a profile (or a shape) to an existing design

Most parts after the first are a new row in a design that already exists. The design must stay valid for every row:

1. **New parameters, a new sketch and new features**, named after the profile (`Profile2040`, `Tap2040L`). Add the features to
   the `config.configure` feature list.
2. **Every sketch must be valid at the parameters' defaults and on every row.** A suppressed feature's sketch is still rebuilt,
   and the defaults are the first profile's. Build each sketch from numbers that keep it valid everywhere: the 2040 sketch takes
   its height from `pitch + core + 2*depth`, not from the shared `h`, whose default is 20. A sketch that is invalid at the
   defaults fails quietly: `solid.extrude` drops its inner loops (the 2040 came out with area 494 instead of 324) and a later
   feature fails with "the reference ... no longer exists". A row that zeroes a parameter the other sketch reads fails with
   "zero-length line". Give every row valid values for every sketch. An inner loop that does not close is dropped just as
   quietly (a 4040 came out with the outline's 1193 mm2 instead of 477): **right after the extrude, compare the body's volume
   / L with the exact area and its face count with what you expect**, before anything else.
3. **The new row suppresses every other profile's features, and every old row suppresses the new ones** (`suppress:` in the
   row). Rules written for one profile are keyed on it (`profile == 2020`): read the existing `config.rule` commands in the recipe
   and add the new profile's own.
4. Without the app or MCP, edit the recipe with a short script: keep one command per line, then `tools/model --force` and
   `tools/check` on a build machine.
5. **Every place that lists the profiles** changes with it: `[declares.matches]`, `[inputs]` choices, `labels`, `examples`
   and `negative_examples` (a profile that becomes valid leaves that list) in `generator.toml`; the parametric
   `generator.toml` rows; the refusal text in `generator.rhai`; the checker's profile list and "not yet" list; the README.
6. **The new profile may not be the old one plus more of the same.** The 4040's bores are not separate circles: each is open
   into the one central cavity, so the section has a single inner loop of lines and arcs. Compute area and moments exactly
   over loops of lines and arcs (Green's theorem), not as "outline minus full circles".
7. **Several closed cavities** (2060: two, 2080: three) are not the 2040's one: `Profile.void`, the cavity outline, the checker's
   cavity probes and the proof hook assume ONE cavity on the origin. Put the cavity centres in `data/profiles.csv` (`void_at`),
   shift the cavity outline per centre in every area and moment sum, and probe the topmost cavity in the checker and the hook.
8. **`solid.thread` on a design with several bodies:** `face: [x, y, z]` resolves against the first body that has a surface at that
   point, and a suppressed body's coincident bore (the 2060's centre bore is the 2020's) fails with "the reference ... no longer
   exists as it was picked". Use `faces: [{body, point}]` with `single_face_selection: true` (`solidcraft-cli help solid.thread`).
9. The code reader runs inside SolidCraft's script limits: expressions nest at most 32 deep (16 inside a function), strings hold
   at most 4096 characters, a script runs at most 100 000 operations. Write small functions.

## 4. Write the code reader and the checker

- **First, a second reading:** someone other than the author of the recipe lists, from the page alone, the feature every printed
  letter ends at. The checker follows that list, not the recipe (`docs/review.md`, "Letters and features").
- **Code reader** (`generator.toml` + `generator.rhai`): the template of the ordering code, the parameters it sets, the row it
  picks. Every code the catalog sells but the design doesn't model is **refused with a message** ("valid type, but not
  modelled"), never built as the wrong part, and every code the catalog does **not** sell (a type not listed for that
  profile) is refused as not sold. Put those codes in `codes.txt` as `!CODE` lines. Which type is sold in which profile lives in
  `data/types.csv`, and three readers must agree on it: the checker (`src/`), the code reader (through `tools/tables`) and
  `codes.txt`.
  The same goes for every option that is sold per type and profile, such as fixed lengths: read each product table row
  by row (a 1000 mm table that lists one profile does not make the length valid for the others) and keep it in `data/`.
- **Derive, never hard-code, what a probe looks for:** a groove's flank slope (45 degrees for a 0.3 x 0.6 groove, 30 for a printed
  120 degrees) comes from its depth and width in the table, and the product table's source id comes from the profile's own
  citation (`TABLE_SRC`), because a profile may cite its own page's table.
- **Part text:** the description names the source page and links the maker's product page. It ends with "Not made, endorsed or
  checked by <maker>.", and it names every tier-2 feature.
- **Checker** (`src/`): `parse(code)` reads the code into what the part must be, straight from `data/*.csv` (not from the
  design's tables); `check(part, design, out)` measures the inserted body (faces, edges, bounding box, holes) and compares every
  printed number; `views(part)` gives camera positions. Copy an existing generator's `src/` as the pattern, then go through
  every place it assumes the first part's shape. For the extrusion that was: how many bores and where, whether a bore is its own
  loop or open into a cavity, how many slots per side, which slot the depth and core rows probe (and whether a slot is centred
  on the axis), closed cavities in the expected area and moments, and the proof hook's bore and slot finders.
- **Expected values are exact.** The checker computes its expected area, moments and volumes exactly from the tables (every
  round and chamfer included). Bands are for comparing with what the source prints, never for the checker's own arithmetic: a
  `volume = area x L` row fails at 0.002 mm2, and that is how a wrong-signed corner correction gets caught.
- **A row that fails for the tool's reason, not the part's** (SolidCraft's mesh-based inertia drifts on a 4 m bar): never
  widen its band. Limit where the row applies, write why next to it in `check.py` and in the README, and tell the reviewer.
- **Proof hooks** (`src/proof.py`, the MISUMI extrusion's is the example):
  - `drawing(code)`: the PDF URL, the page index, a clip rectangle in page points, the outline's line width, the printed overall
    size the scale comes from, and the section plane (`plane`, `at`).
    For artwork explicitly borrowed from another size, return `borrowed_drawing` with
    `vendor`, `drawn`, `requested`, and printed `page` (see `docs/designs.md`).
    The overlay becomes informational; dimension and spec checks still apply.
  - `dimensions(code, section, drawing)`: one row per dimension, with its tier, the printed value, the value measured on the
    drawing, ours, and the tolerance.
  - `views(code, build)`, optional: the views the catalog page draws, made from the measured faces and edges of the built part with
    `runtime/proof/views.py` (the MISUMI stepped shaft's is the example), with a dimension line for every printed letter at the feature it
    ends at on the page. `views.rows` turns the same measured points into the rows of `dimensions`. Pick each feature by its place among the
    measured faces, never as the one nearest to the printed value, and test that moving any dimensioned face by 0.1 mm fails a row.
  - `records(code)`, optional: `{name: command}` for replies that `build.json` lacks (another body's faces and edges, `model.threads`);
    they are read back as `build["records"][name]`.
  - `independent(code, section, build)`: values the source publishes that the design was **not built from**. Examples:
    - extrusions: area, mass per metre, second moments of area;
    - bearings: the published mass, or the envelope against a second table;
    - motors: published mass, or flange against frame size.
    If the source publishes nothing independent, say so in `notes`. Never invent a check.
  - A hook that reads the drawing and our section with the same function agrees even when both are wrong (the cavity-wall finder
    returned the slot cavity's edge, so "wall length 8 / 8" matched for a model whose probe says 4). Check one row by hand against
    the checker's own probe.
  - A multi-profile page: the crop pads the clip by 1.0 x its longer side and shows the neighbour's lettering. Give that drawing a
    `pad` key (0.3 for the 2080 beside the 2060).
  - `notes(code, section, drawing)`: every difference and gap, in plain words: tier-2 features, numbers read from the same
    drawing (not independent), assumed constants such as density, and anything the source doesn't publish.

Then `tools/check <generator folder>`: every code in `codes.txt` is inserted through SolidCraft's `generator.insert` and passes
the spec check, and every `!CODE` is refused by SolidCraft and by the checker. It files its results under
`checks/<the version SolidCraft reports>/` (set `SC_VER` only to pick a release from `SC_RELEASES`; a mismatch with the binary
fails). A failing code's failing rows are printed; the full table is in `checks/<version>/<code>.txt`. A code reader that does
not run (a Rhai error) fails every `!CODE` too, rather than looking like a refusal.

### Where each step runs

Everything that runs SolidCraft (`tools/model`, `tools/check`, `tools/gen`, `tools/shots`, `tools/preview`, and `tools/proof`
without `--skip-build`) runs where SolidCraft is installed: fetch a release from its GitHub releases, set `SC_CLI`, and check
on the generator's minimum version and the newest. `tools/proof` there writes `build.json` and SolidCraft's pictures; the page
half (`--skip-build`) needs only Python with `pypdf pypdfium2 pillow` and a Chromium, and can run anywhere. Delete scratch
files (job scripts, wheels, outputs) from the repository folder before `tools/lint`: it reads untracked files too.
`tools/lint`, `tools/tables`, `tools/provenance` and `tools/build-index` need no SolidCraft: run them anywhere.

A build machine may have no pip packages: for `tools/proof` there, ship the `pypdf` wheel in an untracked folder and put it
on `PYTHONPATH`; it writes `build.json` and then crashes at `pdf_png` (no `pypdfium2`): expected, make the page with
`--skip-build`. `tools/check` writes `checks/<version>/` inside the copy the job runs in, and `--output` brings back only the
named folder: copy each release's folder (two releases in one job: both) into it, then back into the repository.

## 5. Run the proof

Find the clip and the outline's line width first:

```
tools/proof fetch <PDF URL>
tools/proof strokes .proof/sources/<file>.pdf <page index> <x0,y0,x1,y1>
```

It lists every line width drawn in that rectangle with its box. The part outline is the group whose box is the part's printed
size; dimension and centre lines are thinner. Start with a generous rectangle around the drawing and narrow it down.

```
SC_CLI=<solidcraft-cli> tools/proof <CODE>
```

Use a real ordering code, such as `HFS5-2020-500`. It needs `pip install -r requirements-proof.txt` (BSD, Apache-2.0, HPND: never
PyMuPDF, which is AGPL) and a Chromium or Chrome (`CHROME=<path>`, else one on PATH or Playwright's cached browser). The command:

1. Inserts the code in SolidCraft through the generator's design (`generator.insert`), the way a user gets it.
2. Runs the generator's spec check on that inserted part.
3. Reads the section face's exact edges and computes area, centroid, second moments and section moduli.
4. Fetches the source PDF, reads the drawing's vector outline and scales it so the outline has the printed overall size.
5. Measures the distance between the two outlines, both ways.
6. Pictures the part with SolidCraft's own renderer (`solidcraft-cli snapshot`; `--no-shots` skips it).
7. Writes `.proof/<CODE>/index.html`, with every picture an inline PNG: the vendor page rendered with its lettering
   (pypdfium2), and our panels drawn and screenshotted by Chromium. No inline SVG is left to depend on the viewer.
8. Prints the page to `proof.pdf` (headless Chromium) and stacks its pages into `proof.png`. **The PDF is what goes to the
   reviewer.**

`--skip-build` rebuilds only the page from a saved `build.json`. Use it when you change `src/proof.py`.
`--public` also writes the drawing-free `PROOF-<CODE>.md` and `shots/proof-<code>-*.png` into the generator folder (section 6).

Read the page yourself before anyone else does, **in the PDF, not the HTML**: render each page of `proof.pdf` to a picture
and look at every section. Section 1 must show the source drawing with its lettering beside ours; section 2 the overlay and
the zoom; section 5 SolidCraft's pictures. A blank panel or a note saying a renderer is missing means the page is not ready.

- **Verdict:** it must say everything matches, or name what doesn't.
- **Dimension table:** every tier-1 row must say "match".
- **Independent checks:** each must be within its stated tolerance. That tolerance comes from the precision the source prints;
  never widen it to make a row pass.
- **Outline distance:** it should be under half the drawing's line width. A larger distance at one spot is a feature you
  missed (a groove, a chamfer, a notch). Zoom in on it, decide its tier, model it or list it, and run again.
- **Pictures:** the part looks like the catalog picture and sits at the origin.

If something doesn't match, fix the design or list the difference in `notes`. Nothing is hidden. A row that fails stays
visible on the page.

## 6. What stays local and what goes in the pull request

| Stays on your computer (git-ignored) | Goes in the pull request |
|---|---|
| The vendor PDF, the rendered drawing, `.proof/<CODE>/` (`index.html`, `proof.pdf`, `proof.png`: they show the vendor's drawing) | The recipe, the code reader and its tables, `data/`, `sources.toml`, the checker (`src/`), `codes.txt`, `checks/<version>/` |
| The built model `<design>.sc` (CI builds it from the recipe and attaches it to the run; a release attaches it with its SHA-256) | The drawing-free proof, `PROOF-<CODE>.md` and `shots/proof-<code>-*.png`, written by `tools/proof <CODE> --public` (one file per proved code; a new profile adds its own and leaves the earlier ones): every number, the notes, the spec check, our own section picture and SolidCraft's pictures, and the command that regenerates the full page. Its text also goes in the PR description |
| Maker CAD files (never committed, never copied from) | Your own screenshots (`shots/`) and `preview.png`, made by `tools/shots` and `tools/preview` |

Never upload the proof page or a picture of a vendor drawing anywhere: not the PR, an issue, a gist or a chat. A maintainer who
wants the page runs `tools/proof` themselves; it is reproducible from the repository and the public PDF.

## 7. One part per pull request

1. One part (one profile or one size) per pull request. Its commits start with the generator id, and it raises the
   generator's `version`.
2. Run the checklist in `CONTRIBUTING.md` (`tools/model`, `tools/check`, `tools/provenance`, `tools/build-index --check`,
   `tools/lint`).
3. The PR text holds the proof summary (step 6) and the exact command that reproduces the page.
4. A maintainer opens the model CI built, reruns `tools/proof <CODE>`, reads the page and checks the part in SolidCraft by hand.
   The PR is merged only after that. The next part waits for this one.
