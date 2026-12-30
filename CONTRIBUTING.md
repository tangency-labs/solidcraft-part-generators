# Contributing

## Open an issue first

Before building a new generator, manufacturer or series, or changing how all generators work (`runtime/`, `schema/`, `tools/`,
workflows, the rules on this page), open an issue with the matching template and wait until a maintainer agrees that it fits.
That way we agree the approach before anyone spends time on it.

Problems with a part come in two kinds, with a template each, and both are welcome: **something is wrong** (a dimension that
does not match the catalog, the wrong part for a code, a missing or extra feature, broken geometry) is a defect and fixed
first; **more (or different) detail** (the part is correct but simplified, or you want another option) is a request, weighed
against file size and speed. Parts are simplified on purpose where that does not change fit or function.

Small fixes to docs and tools can go straight to a pull request.

Pull requests only: nothing is pushed to `main` directly. Coding agents read `AGENTS.md`.

## Clean-room and sources (the rules that cannot be broken)

- **Only public sources, ranked as in "What counts as correct" below.** No vendor CAD (STEP, IGES, native files), no logos, no photos, in the repository or its history.
  `tools/lint` fails on CAD files, on images outside `icon.svg` / `preview.png` / `shots/`, and on `<image>` inside an svg.
- **No other CAD program or generator's code or data** was consulted. Do not copy a number from a forum or another library. A reseller's page is the last source in the ranking and is used only when nothing higher publishes the number.
- **Comparing against maker CAD only where its license allows it.** MISUMI's CAD terms of use do not clearly allow analyzing downloaded CAD data, so a MISUMI part is never checked against MISUMI CAD.
  Its dimensions are only ever set or fixed from the published catalog.
- **Every dimension cites a source**: `data/*.csv` rows carry a source id and page; `sources.toml` gives catalog, edition, URL, page, and whether the
  number is printed ("labelled" / "published") or measured from the vector drawing ("measured"). A number that is neither is "approximate" and is shown as appearance only.
- **Appearance is separate and labeled.** Anything not in the catalog (groove shapes, caps, colors, screws) is tagged "appearance, approximate" in the part
  and listed under `not_guaranteed` in `generator.toml`; it never gets a dimension check.
- **No personal paths or addresses** in any file (`tools/lint`, inflate-aware: PNG chunks are scanned too).
- **No merge conflict markers.** `tools/lint` fails on a line git writes into a file it could not merge.
- US English everywhere: code, comments, commit messages, docs (center, aluminum, color, catalog, -ize, license as noun and verb). Keep file names and identifiers unchanged; quote published document titles as published.
  `tools/lint` rejects UK spelling in user-visible fields. Published `source.catalogue` titles and code identifiers are excluded.

## What counts as correct

A generated part is correct when it matches the best public source it names. Every generator names its sources, and every part it makes is checked against them.

### Which source wins

When sources disagree, the higher one in this list wins:

1. The maker's own STEP or other CAD model.
2. The maker's drawing, datasheet or catalog page.
3. The standard the part is made to (ISO, DIN, JIS, ANSI, NEMA and so on).
4. A reseller's page.

Name the source you used, with a link. If you used a lower source while a higher one exists, say why: for example, the maker's CAD license does not allow comparing against it.

### Interface features must match

These are the dimensions another part fits against. They must match the source exactly, within the tolerance the source prints:

- the envelope (overall size);
- mounting holes and their pattern;
- the shaft, the pilot and any other locating feature;
- any other dimension the source prints for fitting the part.

### Three tiers: printed, drawn, not shown

Each feature of the part falls into one of three tiers:

1. **Printed in the source.** The dimension is a number on the drawing or in a table. The model must match it.
2. **Drawn but not dimensioned.** The feature appears in the source drawing but has no number. Measure it from the drawing at
   the drawing's own scale, and mark it "measured from the drawing; not a printed dimension" in the generator's sources and
   in the part's text.
3. **Not shown.** The source shows nothing (a cosmetic chamfer, an inner pocket, a logo recess). Use a reasonable shape or
   leave the feature out, and mark it approximate in the part's description and in the generator's list of features it does
   not guarantee.

An unmarked guess counts as a claim, and the source has to back it up.

**Scaled values.** A depth without a printed dimension of its own size never comes from another feature: it stays out, or is
marked as scaled. When a view drawn for another size is scaled, every printed height of the same figure counts, whichever view
shows it at the same scale; widths (W, WR, WB, B) don't, because a block's width says nothing about its heights. The smallest
result is taken, rounded down, and the data row is `derived`.

If the source's own printed figures contradict each other, see "Declared source conflicts" in `docs/review.md`.

### Proof in the pull request

Each pull request carries:

- a table with one row per dimension: the source value, the model's measured value, the difference, and the source link and page
  (`tools/proof <code>` writes it, with independent checks against published values and the distance to the catalog drawing's
  outline; `tools/proof <code> --public` also writes the drawing-free `PROOF-<CODE>.md` and `shots/proof-<code>-*.png` into the generator folder: commit those, and put their summary in the pull request; the page itself, which shows the vendor's drawing, stays on your computer);
- where the maker publishes a STEP model and its license allows comparison: the output of a script that compares the envelope, the mounting holes and the shaft automatically.

Maker STEP files are only compared against. Never commit them, and never copy their geometry into the generator.

### When a part is rejected

A part is rejected for only three reasons:

1. **No source:** the generator names no public source.
2. **It contradicts its source:** a dimension the source prints does not match.
3. **Wrong interface:** an envelope, hole, shaft or pilot dimension is wrong.

Disagreements about style, approximation choices or unpublished details are review comments, not reasons to reject the part.

## Pull request checklist

A generator is a SolidCraft design you insert: its recipe (SolidCraft commands), its code reader and its checker
(`docs/designs.md`). Adding one part step by step, for a person or an AI agent: `skills/prove-a-part/SKILL.md`.

How the repository is organized (commit subjects, versions and tags, CI scope, owners): `docs/repository-layout.md`.

1. One generator (or one data change) per pull request, agreed in an issue first if it is new. Commits that touch only that generator start with its id (`misumi.hfs.extrusion: ...`), and the PR raises its `generator.toml` `version`.
2. The design is committed as its recipe, never as a `.sc` (`tools/model <dir>` builds it), and its tables are what
   `tools/tables <dir>` writes from `data/`. `tools/check <dir>` passes on the
   current SolidCraft release: every code inserted through SolidCraft passes the spec check and every `!CODE` is refused;
   commit the new `checks/<version>/` files. A design that an older SolidCraft release in CI's matrix cannot build declares
   `min_solidcraft = "X.Y.Z"` in every `parametric/*/generator.toml` of the generator. SolidCraft refuses it on older
   releases and names the version needed, `tools/check` skips them with a SKIP line, and the generator page states it.
   **The checker and the recipe must not come from the same reading.** One reader says for every printed letter which feature
   its lines end at, from the page alone; another writes the recipe. The checker follows the first list and measures the feature
   itself, not the parameter the recipe was given. The PR text holds the list. How: `docs/review.md`, "Letters and features".
3. `tools/preview <dir>` (rendered, never a vendor image) and `tools/provenance <dir>`; commit `preview.png` and `PROVENANCE.md`, and the `PROOF-<CODE>.md` that `tools/proof <code> --public` writes.
   If the preview exceeds the package size limit, run `tools/preview-fit <dir> ...` (requires Pillow).
   It tries lossless PNG optimization first, then progressively smaller color palettes, without resizing.
   It reports before/after bytes; `tools/preview-fit --check <dir> ...` reports oversized previews and exits 1 without writing.
   The tool and package tests share a strict 200 KiB boundary.
4. Every ordering-code template starts with literal text or a choice/letter-map field: `tools/lint` reports an empty
   prefix. A leading choice lists the types the design draws first, within the first 64 prefixes. No other generator's
   design may read your codes (`tests/test_code_ownership.py`). Run the light checks below and regenerate
   `index/catalog.json` with `tools/build-index` when needed; never edit generated files by hand.
5. The PR text says what was checked and what was not (the "Not guaranteed" list). Reviewers: re-read each dimension against the cited page and sign off in
   the PR; that sign-off is what raises a generator from Checked to Reviewed (`review.toml`). The PR text holds the proof
   summary and the `tools/proof` command that reproduces it.

6. A maintainer checks the generator by hand before it is merged: the parts themselves in SolidCraft (the models CI built from the recipe), the proof page and a sample of
   dimensions against the cited pages. No generator is merged on CI alone, and pull requests are taken one generator at a
   time.

## Guarantee levels

Checked (automatic spec check passes for every code in `codes.txt`), Reviewed (+ an independent reviewer who is not the author), Drawing-matched (+ a
comparison with the vendor's configured-part drawing, only where the vendor allows it). Nothing below Checked is published.

## Before you push

Run the light checks used by `quick.yml` (no SolidCraft), plus the commit checks from `privacy.yml`:

```
python3 -m unittest discover -s tests -q
tools/provenance --check
tools/lint
tools/tables --check
tools/row-check
tools/build-index --check
tools/workshop --check
tools/test-workshop
tools/versions check origin/main
tools/privacy origin/main..HEAD
tools/commit-scope origin/main..HEAD
```

`tools/row-check [<dir>]` compares every configuration row of every recipe, and every table of every code reader, with the
`data/*.csv` cells they stand for, so a wrong number is found even in a row no code of `codes.txt` builds. Which data column (or
fixed formula of columns) a parameter stands for is written in `runtime/row_maps/<generator id>.toml`; the format is at the top of
`runtime/row_check.py`. A new parameter or renamed column fails until the map says what it is, or `unchecked` says why it stands
for no data value. It also lists the rows no code of `codes.txt` builds, each with a code to add (`--unbuilt` for all of them), and
`--release <tag>` says whether a difference is in a release. A known difference that another pull request will fix goes in
`tools/row-check-allow.toml` with both values, the date and the reason; the entry must be deleted with the fix, or the check fails.

`tools/mass-compare [<dir>]` multiplies the volume of the drawn part by the density of the printed material and compares the result
with the mass the catalog prints. It lists every row more than 10 % off (5 % for plain blocks and brackets) with what explains it: a
hollow, a rib, a material, a rounding, or a wrong shape. It is evidence only: a difference is never a check row and never changes a
shape by itself; it says which page to read again. Record a printed mass as a column of the generator's data, with source and page, and
say in `runtime/mass_maps/<generator id>.toml` which cell it is and which body is made of what (the format is at the top of
`runtime/mass_compare.py`; densities are in `runtime/densities.csv`). A page that prints no mass gets a line with that reason in
`runtime/mass_maps/none.toml`.

If generated files are stale, run `tools/tables`, `tools/provenance` and `tools/build-index` as needed, then check again.
The spec check runs on GitHub in `generator.yml`, nightly on main or by hand, on SolidCraft 0.55.0, 0.57.0 and 0.78.0.
Each night `tools/nightly-plan` chooses the generators: those that changed since the last nightly that passed (their own files, or shared
code their spec check runs), plus the seventh of the others whose turn it is that day. A night that failed, was canceled or did not
start is made up for by the next one. When `main` has not moved since a pass, the generated-files and held-part jobs are skipped and only
the rotation runs. The summary of the **plan** job names every generator that is not checked, with the day it is next due, and every
skipped job with its reason. The generators are split into jobs of about two hours each; when a job takes much longer, raise the
seconds per code in `runtime/nightly.py`.
A hand run checks every generator unless its `generators` input names folders
(`gh workflow run generator.yml --ref <branch> -f generators="vendors/hiwin/crg/guideway"`); then
import its records with `tools/take-records --only <id>`.
Its spec-check matrix fails only for failed codes or tool errors, and uploads the check records as
`spec-checks-sc-<version>`, or `spec-checks-sc-<version>-part<n>` when there are several jobs per version. An artifact holds only the
generators its job checked, and a code that could not be built has no record in it. A separate **generated files (committed tree)** job runs provenance, lint, tables, catalog-index,
and Workshop checks on a fresh checkout, without the matrix's newly written records. It reports stale file paths in the
check logs and runs all checks even if one fails. A red generated-files job therefore describes the committed tree;
it does not mean that a code failed the spec check.
Pull requests run the light checks and build changed designs in `quick.yml`; they do not run the full spec matrix.
Two offline gates run on every PR: `tools/preview-fit --check` checks every preview the PR
adds or changes against the shared strict 200 KiB limit, and `tools/table-check --coverage`
reports every generator with a `table-check.toml`. The job summary contains one row
per mapped generator with checked, intentionally unchecked, and unmapped column counts.
Coverage report errors fail the job; unmapped columns are informational for now
(the workflow does not use `--strict`). Neither gate accesses PDFs or the network.

Run `git config core.hooksPath tools/hooks` once per clone. The pre-push hook runs `tools/lint` (files) and `tools/privacy`
(commit messages and author addresses) and `tools/commit-scope` (generator id in the subject) and refuses personal paths, development-session links or trailers, vendor CAD and stray
images; use your GitHub noreply address as the commit email. The `privacy` workflow runs the same checks on every pull request.
To keep your own words out too (machine names, say), list them, one regular expression per line, in
`~/.config/sc-parts/private-words` (or the file `$SC_PARTS_PRIVATE_WORDS` names); that file stays on your machine.

When a change to a design must not alter parts that designs already hold, `tools/rebuild-check DESIGN --old-ref REF --code CODE`
inserts CODE with the design as of REF, swaps in the current design, rebuilds the saved design with `component.update_links` and
compares every body (volume, bounding box, faces, edges, vertices); `--control OLD=NEW` alters the recipe and must show a
difference. With `--refused-now`, for a spelling that the current version refuses, the saved design also has a block of its own that is
changed before and after the update: new input must be refused and the held part must stay the same. With `--new-shape`, for a
corrected shape (`docs/designs.md`, "Shape revisions"), the held part must stay the same in the same way, and CODE as new input must
give another volume. With `--corrected-now`, for the exception that saved parts get too, the held part must stay the same until its links are
updated and must then equal CODE as new input (`--saved-change MM3` if the part has a shape revision too and only its volume may change, by MM3). `--moved-now` makes the same steps
for a code whose bodies the current version draws elsewhere, such as blocks at another spacing on a rail: new input must show the move and no
body of the held part may move.
The `rebuild` job of `generator.yml` runs these checks.

Import unpacked `generator.yml` artifacts with `tools/take-records <folder>`; each included generator/version exactly replaces its committed checks, including deleted reports.
The tool rejects FAIL rows unless `--allow-fail` is given, then regenerates provenance and the catalog index locally without network or git access.
Use repeatable `--only <generator-id or path>` options to import a subset, for example
`tools/take-records <folder> --only hiwin.ag.guideway --only vendors/hiwin/eg/guideway`.
Only those generators' records, provenance, and catalog index entries are refreshed;
other generators are reported as skipped and left unchanged. Unknown selectors are refused
before any files are written. Without `--only`, all included generators are imported as before.
To summarize an unpacked `generator.yml` artifact download, run `tools/check-summary <folder>`
(no network or git access). It reports code counts by generator and SolidCraft version,
then groups failed checks across versions with an example and affected codes. Output is
limited to 150 lines; `--full` shows everything. Preserve the artifact directory structure
(`vendor/series/family/checks/version/*.txt`). Build errors are only in job stdout, so
include saved `.log` files under `spec-checks-sc-<version>/` to group those errors too.

## Compare printed catalog table cells

`tools/table-check [GENERATOR ...]` compares data CSV cells with the cited PDF's
text layer using BSD-licensed `pypdf`. Install `pypdf` separately. The catalog
cell workflow runs this check for changed mapped generators and caches downloads
by source URL. No PDF, page image, or catalog prose belongs in the repository.
The default local cache is outside the repository; `--cache` selects a cache
directory. `--pdf URL=PATH` reads an existing local catalog without network access.

`tools/table-check --coverage [GENERATOR ...]` lists every `data/*.csv` column
as checked, unchecked with a reason, or unmapped. It reads only CSVs and
`table-check.toml`, requires no PDF dependency or cache, and does not write pass
records. Add `--strict` to exit 1 if any column is unmapped. Checked means a
column supplies a mapped cell (including value-template fields); it does not
claim that every row has been compared. Key and metadata columns are not
implicitly checked. Declare intentional omissions in `table-check.toml`:

```toml
[[unchecked]]
csv = "data/blocks.csv"
column = "source"
reason = "Citation metadata, not a printed dimension."
```

Generators without a map report all columns as unmapped. Blank omission reasons
are errors. Coverage reporting leaves existing checks and pass records unchanged.

Each generator's `table-check.toml` lists `[[table]]` entries with a CSV path,
source id, printed `page`, one-based `pdf_page`, `key_template`, `row_pattern`,
and CSV-to-printed-header `columns`. `header_y` and `body_y` bound the table in
PDF page coordinates when labels repeat elsewhere on a page. Column boundaries
are midpoints between header origins. `shared_distance` limits assignment of
cells printed between paired model rows. Long-form CSVs can specify
`label_column` and `value_column`; `row_page` selects rows from a single page.
Missing or ambiguous headers and cells fail, as do unequal numeric or literal
values. Each mismatch reports generator, CSV, row, column, ours, printed, and
page. Only an exact, cited pair in `data/conflicts.csv` exempts a conflict.

The license guard in `runtime/license_guard.py` rejects GPL/AGPL PDF imports
and workflow pip installs; keep its dependency list centralized. Use `pypdf`
for text extraction, at the exact version in `requirements-proof.txt`: the table check reads text
positions, and versions differ (6.4.1 and 7.3.0 split some MISUMI and HIWIN cells differently), so
`table-check.yml` installs that same version. Offline parser tests do not require the PDF dependency.

Before pushing a mapped generator's data change, maintainers run
`tools/table-check --cache DIR` against their local catalog cache and commit the
resulting `table-check.pass`. Cache files are named `sha256(url).pdf` (the
lowercase hexadecimal SHA-256 of the UTF-8 URL). Alternatively use
`tools/table-check --pdf URL=PATH`; repeat this option for multiple sources.
The source's `sha256` pins the PDF edition; a different edition is refused.
`tools/table-check --verify` checks the committed data and edition fingerprints
without a PDF. Missing or stale records fail CI and prevent release packing.
A release requires a clean local table-check, including MG.

Joined text-show runs are split when the gap after a glyph exceeds 0.6 times
its font size (in horizontally scaled text space). Positions include font
widths, character and word spacing, horizontal scaling, text and page matrices,
and TJ adjustments. Ordinary single-cell runs retain their existing origins.
When several runs share an origin, a joined run must uniquely match the full
decoded text there (ignoring whitespace only); indistinguishable overprints fail.
A smaller raised numeric exponent attached to a value is recorded as
`0.742x10^4`, for example. A column whose CSV stores the plain number declares
`power_of_ten = true`, which reads that notation as exactly 7420 (the printed
mantissa digits are kept; nothing is rounded) and fails any other notation.
No implicit exponent conversion is performed without that rule.

Column rules live under `[table.rules.COLUMN]`: `strip_prefix = ["Ø"]`
requires diameter notation, while `thread = "M"` requires a thread size.
`coarse_pitch = true` reads a printed `M5 x 0.8P` as `M5` only when the
pitch is that size's ISO coarse pitch (a fine pitch stays a mismatch), and
`thousands = true` reads `4,000` as 4000 when the commas group by three.
Only one notation is allowed per rule. A `by_key.MODEL` subtable replaces the
rule for that model, for columns whose interface type varies by model.
Undeclared columns keep exact numeric or literal comparison.
`range_part = "min"` or `"max"` selects exactly one endpoint of a printed
numeric range. The only accepted separators are ASCII `~`, ASCII `-`, and
`Œ` (the S35 tilde as decoded by pypdf's positioned extraction). Both endpoints
are required, and reversed ranges fail. Other dash and tilde glyphs fail.

`csv_range = ":"` compares both endpoints of a CSV cell such as `3.5:6`
with a printed range such as `3.5Œ6`. Declare the exact nonempty CSV separator;
the printed separators are the same as for `range_part`. Both endpoints must
match numerically, in order, without rounding. Missing endpoints, scalar cells,
and reversed ranges fail. This rule cannot be combined with other notation rules.

`list_values = true` compares a CSV pipe-separated set such as `1000|4000`
with the complete set in that row's single mapped printed cell. Printed values
use `|` by default; `list_separator = ","`, for example, declares a different
literal separator. Whitespace around elements is ignored; order is immaterial.
Missing, extra, duplicate, empty, or nonnumeric elements fail. The mapped cell
must contain the whole set: neighboring rows or products are never searched.
These rules are opt-in; existing maps and pass record format stay unchanged.

HTTP 403 reports catalog unavailability with exit code 3; CI skips the PDF
comparison and records the message in its summary. Mismatches still exit 1.

HIWIN generators must have a map and a current pass record for verification and
release. This requirement applies only to HIWIN for now; MISUMI generators
without maps are not refused yet. Catalogs without a text layer may be listed
in `tools/table-check-exempt.toml` with the generator id, source id, and reason.
A catalog file that isn't read by machine may be listed there with `reviewed = true`,
when another reader compared the rows. That exemption holds only while `review.toml`
names a reader other than the author, has the verdict `agree` for every dimension row
(`corrected` is not enough), and its `sources_hash` matches the current data: after any change
to `sources.toml` or `data/*.csv`, `tools/table-check --verify` fails until another
reader has compared the rows again.
Exemptions are reported explicitly and do not count as comparison passes.


MISUMI layouts can opt in to these table-map options (all coordinates are PDF
page points):

- `key_strip_prefix = "D"` removes exactly that literal prefix after matching
  `row_pattern`; keys without it are rejected.
- `key_x = [left, right]` bounds key origins when selectable heights or length
  lists occupy the same column band.
- `header_x = {counter_depth = [888.8, 889.6]}` selects a column header by its
  x band rather than text, within its header y band. This is position-based,
  edition-specific mapping; test it against recorded cells from the real page.
  Include neighboring headers or anchors so midpoint column boundaries stay valid.
- `region = [left, bottom, right, top]` selects side-by-side subgroups before
  header detection; repeated headers at the same height require separate regions.
- `merged_columns = ["L", "W"]` assigns values only within the horizontal
  painted PDF rules enclosing each row at the median distinct body-text x origin
  in that column. Missing enclosing rules fail. Increase `shared_distance` explicitly for tall cells.
  This option uses pypdf vector paths, not page images. It currently requires
  untransposed tables.
- `[table.rules.COLUMN]` may declare `negate = true` to compare a stored
  magnitude to a nonpositive printed number. A positive printed number fails.
  `empty_dash = true` compares an empty CSV cell to a literal printed dash;
  `empty_dash = "Š"` declares an edition's exact extracted dash glyph instead.
  A printed number or missing cell fails. Without this option, empty cells
  retain their existing skip behavior.

Consecutive PDF text-show operators share a cursor until a text-positioning
operator resets it. The extractor places those glyphs at their advanced origins
and joins fragments within a cell. Horizontal glyphs are ordered by their actual
x positions, including runs with negative advances. Split mantissa and `10` shows
are assembled before a smaller raised adjacent exponent is attached; a distant
number cannot supply an exponent. These extraction repairs require no map changes
and retain table-check tool version 2 and existing pass record fingerprints.

Additional cell rules are opt-in under `[table.rules.COLUMN]`:

- `list_index = 0` selects the first CSV pipe-separated numeric element;
  `list_count = 2` requires exactly two elements. Indices are zero-based and
  order matters. Empty, duplicate, extra, missing, or nonnumeric elements fail.
  Map separate printed columns with `value_templates` pointing to the same CSV
  list, declaring the corresponding index and total count on each column.
- `multiline = true` assembles all text baselines inside the horizontal drawn
  rules enclosing the row at the median distinct body-text x origin in the
  column, preferring origins inside the vertical rules around the header. If
  none lie there, body origins resolve an overhanging header. Text is assembled
  top to bottom and left to right. It requires an untransposed table and enclosing `table_rules`;
  missing rules or empty cells fail. Other columns retain proximity selection.
- `literal_suffix = "mm"` or `literal_prefix = "Depth "` requires that exact
  literal and compares the remaining numeric text. The literal is case-sensitive
  and preserves internal spaces; only outer cell whitespace is ignored.
  Undeclared labels, other units, and extra text fail. These numeric affix rules
  are alternatives to other numeric notation rules.

The dash rule may additionally declare `csv_empty = "NONE"`. This requires
that exact CSV sentinel and the exact declared printed dash, without whitespace
or glyph normalization. A blank, number, other sentinel, or other dash fails.

`printed_alternative = "()"` with `list_separator = "/"` compares a CSV pair
such as `8/7` to exactly `8 (7)`. Both elements must match in order:
numbers compare exactly without rounding; labels such as `M4` compare as exact
literals. Repeated alternatives such as `M4/M4` are allowed. Missing, extra,
swapped, or unequal alternatives fail. These rules apply only when declared
under `[table.rules.COLUMN]`.

A numeric column containing several shared keys can declare
`shared_key = "space"` as its only notation rule and must also be listed in
`merged_columns`. Each distinct positioned text run in the selected ruled
cell supplies one complete numeric key. A CSV value must match one of those
keys exactly; a single run containing `1820` or `18 20` is never split into
18 and 20. Duplicate, overprinted, and nonnumeric keys fail. Neighboring
ruled cells cannot supply another key. This rule is opt-in.
