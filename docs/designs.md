# Designs: what a generator is made of

A generator is a SolidCraft design you insert: type the ordering code, get the part. This page is the format. The how-to, for a
person or an AI agent adding one part, is `skills/prove-a-part/SKILL.md`.

```
vendors/<vendor>/<series>/<generator>/
  generator.toml            what the generator is: id, version, the codes it declares, the guarantee, the checker's entry points
  data/*.csv  sources.toml  every catalog number, with its source and page; data/conflicts.csv declares a printed value
                            that contradicts the source's own others, data/materials.csv a density per stated material
  codes.txt                 the codes tools/check inserts (and the `!CODE`s it must see refused)
  parametric/<design>/      one folder per design: exactly what SolidCraft's generator.insert takes
    generator.toml          format solidcraft-generator/2: the code template, the parameters, the configuration rows
    generator.rhai          the code reader
    tables/*.csv            the catalog rows the code reader looks up (tools/tables writes them from data/ through
                            src/tables.py; never typed by hand, and CI fails when they drift; tools/row-check compares
                            them, and the recipe's configuration rows, with data/)
    <design>.recipe.json    the recipe: the SolidCraft commands that make the model
    <design>.sc             the model, built from the recipe (never committed)
  src/                      the checker (Python): parse, check, shots, proof
  checks/<SolidCraft version>/  what tools/check measured on every code
  PROOF-<CODE>.md  shots/   the drawing-free proof of a code (tools/proof <code> --public) and our own pictures
```

## The ordering code picks a design, a row and parameter values

```
HFS5-2020-500  ->  code reader  ->  design hfs-extrusion, row 2020, {length: 500 mm, type: HFS5, ...}  ->  generator.insert
```

The code reader is SolidCraft's: `generator.toml` holds the code template (fields, separators, allowed values), and
`generator.rhai` turns the fields into a configuration row and parameter values, or refuses with a message. It runs inside
SolidCraft's sandbox, with the tables in `tables/` as its only data. `solidcraft-cli` runs it with the `generator.parse`
command (the reading alone) and `generator.insert` (the reading, then the part, inserted into the open design).

**A wrong code gets a sentence.** `parse_float()` and `parse_int()` stop the script on text that is not a number, and the user then sees a
raw script error. The template does not prevent it: a text field with `escape = "[0-9]"` takes letters too, and `parse_int()` also fails on
19 digits or more. Check the digits (and the length, before `parse_int()`) first, and refuse with the values the catalog lists.
`tests/test_raw_script_errors.py` looks for a parse call without a check in front of it and tries damaged forms of the listed codes.

**Several designs.** A design covers every shape its configuration table can drive: one sketch per profile, features suppressed
or not by rules, dimensions set by parameters. A shape that needs a different topology, one that no row of the design can reach,
is a second design folder next to the first, with its own recipe, code template and code reader. For one ordering code exactly
one design's reader accepts it; `runtime/model.py` asks each design in turn and `tools/check` fails when two accept the same
code. A user, a release and the parts index see one generator either way.

## The recipe is the source; the model is built

`<design>.recipe.json` is `{"commands": [{"command": "...", "params": {...}}, ...]}`, the command list `solidcraft-cli run`
takes. It holds the whole parametric model: parameters, sketches, features, the configuration rows and their rules (rules name
features by name). `tools/model` runs it once and writes `<design>.sc` next to it:

- **On your machine**: `tools/model`, `tools/check`, `tools/gen` and `tools/proof` build it when the recipe or the SolidCraft
  release changed. Git ignores it.
- **On a pull request**: `quick.yml` builds the models of the changed designs and uploads them as the run's `models-sc-<version>`
  artifact. Reviewers open that file in SolidCraft.
- **On a release**: `release.yml` builds every model again, runs the spec check on every code, and attaches each design's
  package (with its model) to the GitHub release with its SHA-256 (`docs/workshop.md`).

A design changed in SolidCraft's window or over MCP goes back into the recipe with `tools/model --from my.sc
parametric/<design>/` (SolidCraft's `script` export of the design history; it leaves out the configuration table, so the
`config.*` commands already in the recipe are kept). The recipe, not a saved `.sc`, is what is reviewed and shipped.

## Shape revisions

A part in a saved design never changes shape by itself. `component.update_links` rebuilds it from the current recipe with the parameters
stored on its link, so a correction to the shape of a released part goes behind one number:

- The recipe has the parameter `shape_revision` (`"unit": ""`) with the default `1`, the shape as released. It is not a column of the
  configuration table. A part saved before it has no stored value and keeps the default. One number per recipe, not a switch per fix; a
  recipe gets it with its first correction.
- A correction is drawn only from its revision on. A changed value is `if(ge(shape_revision, 2), 18 mm, 17.845 mm)`: new, then released.
  A new feature gets a rule pair that turns it on at `shape_revision` ge 2 and off otherwise. Revision 1 must give exactly the released shape.
- New sketches and features go after the last `config.row`, and nothing before the rows is added, removed or moved: SolidCraft numbers rows
  and features in the order they are made, and a saved link finds its row by that number.
- The code reader passes the newest revision, so new input gets the corrected shape. The checker checks the newest shape only.
- A revision is needed when a body, a face or a volume changes. A thread is only a marking on a hole or shank that is already there: its
  length may be corrected in place, for saved parts too, when `tools/rebuild-check` shows identical faces and volume for saved parts of every
  size it touches. The release note says what was wrong (`misumi.mtwz.support-unit`: 15.5 instead of 25 mm).
- One exception, which a maintainer decides case by case: a correction that every saved part gets with its next link update, because the old
  shape leads to a wrong purchase or an unsafe joint (`hiwin.crg.guideway`: a thread modeled too deep, so the chosen screw bottoms out). It is
  drawn without a condition on `shape_revision` and touches only the feature that misleads. A test shows that revision 1 is otherwise the
  released recipe, `tools/rebuild-check --corrected-now` proves it on saved designs, and the release note opens with it: which parts, by how
  much, and what to check.
- The next correction raises the number (`ge(shape_revision, 3)`). The generator's README names each revision in one line, and the release
  note tells members to insert the code again for the new shape.

The part's panel cannot say that a newer shape exists: SolidCraft writes the description when the part is inserted and keeps it through a
link update, without running the code reader again. The release note is where members read it.

`tools/rebuild-check --new-shape` proves both halves on a design saved with the released version, and a test pins the digest of revision 1
(`tests/shape_revision.py`).

## The checker is separate on purpose

`src/` reads `data/*.csv` itself, never the design's `tables/`, and reads the code itself (entry `parse`). `tools/check` inserts
each code with SolidCraft and runs the check (entry `check`) on the inserted body: faces, edges, holes, bounding box and
section, against the printed numbers. A mistake in the recipe or the code reader shows up as a failed row, because the check never
sees them. One kind does not: when the recipe and the checker were written from the same reading of the drawing, both use a right
number for the wrong feature and agree. So they must come from two readings (`docs/review.md`, "Letters and features"). `tools/proof` goes one step further, to the catalog drawing itself
(`skills/prove-a-part/SKILL.md`).

Entry points in the generator's `generator.toml`:

```toml
[entry]
parse = "ext:parse"        # code -> the part the check expects (raises ValueError for a code the generator refuses)
check = "check:check"      # (part, inserted design, scratch folder) -> the spec-check rows
shots = "shots"            # views(part): camera positions; extras(code): optional shots-only commands (never in the part)
```

## The two readers must agree: `tools/parity`

A generator reads an ordering code twice: the Rhai reader in `parametric/<design>/generator.rhai` (what SolidCraft runs) and the
checker's `parse` in `src/` (what `tools/check` expects). `tools/check` compares them on `codes.txt` only. `tools/parity` compares
them on many generated codes:

```
tools/parity vendors/<vendor>/<series>/<generator> [--n N] [--out DIR] [--only invalid]
```

Per generator, `runtime/parity_codes/<id, with _ for . and ->.py` makes the codes from the generator's own `data/*.csv` (every type
x profile x a spread of lengths, plus alteration/boundary probes that may be refused, then targeted invalid ones: a type not sold in the
profile, a length out of range or off the step, a fixed length not sold, an unknown or doubled alteration) and says how to put the
checker's reading in the shape of SolidCraft's `generator.parse` reply. It writes `parity.md` and `parity.json` and exits 1 on any
code where:

- one reader accepts and the other refuses (`rhai-accepts-python-refuses`, `python-accepts-rhai-refuses`),
- both accept but the row, a parameter or a property differs (`params-differ`),
- the Rhai script itself fails rather than refusing (`reader-failed`).

Two refusals that read differently are listed too (`both-refuse-text-differs`) but do not fail the run. The Rhai side needs
`solidcraft-cli` (`SC_CLI`), so it runs on a build machine: many `generator.parse` commands go in one `solidcraft-cli` run. A new
generator needs its own code maker before it can be checked this way.

## Supported SolidCraft releases

0.55.0 and newer: the first release with `generator.parse`, `generator.insert`, and configuration rules that name features.
`generator.yml` checks each generator on every supported release the night after it changes, and at least about once a week.

The proof hook's `drawing(code)` may return `borrowed_drawing`, a dictionary
with `vendor`, `drawn`, `requested`, and `page` (the printed source page).
Declare it only when the cited page identifies another size's reused view.
The verdict names both sizes and treats overlay distances as information only;
dimension and spec checks still apply. `schematic=True` likewise makes an
unscaled overlay informational. Without these declarations, ours-to-source
distance tests the outline against the stroke width (or the filled-band rule).
Source-to-ours distance lists catalog lines not modeled and never fails a part.
