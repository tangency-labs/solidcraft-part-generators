# solidcraft-part-generators: instructions for agents

Catalog part generators for SolidCraft. A generator is a SolidCraft design you insert: type the ordering code, get the part.
Its parametric model is committed as a recipe (SolidCraft commands), a Rhai code reader picks the row and parameter values, and
a Python checker measures the inserted part against the cited catalog tables. Every dimension is cited to the manufacturer's
published catalog. **To add or prove a part, follow `skills/prove-a-part/SKILL.md`.** Humans start at `README.md` and `CONTRIBUTING.md`; this file is the short form for
coding agents, and those two files win if they ever disagree.

## Hard rules

1. **Clean room.** Numbers come from the public sources ranked in `CONTRIBUTING.md` "What counts as correct". Manufacturer
   CAD (STEP, IGES, native files) is never committed or copied from, and compared against only where its licence allows it
   (never MISUMI's). Never copy a number from a forum, another CAD program or another parts library; a reseller's page is
   the last resort. No manufacturer logos, photos or page images in the repository.
2. **Every dimension cites its source**: page and table in `sources.toml`, a source id on every `data/*.csv` row. A number
   with no citation is "approximate" and appearance only; it never gets a dimension check.
3. **Issue first** for a new generator, manufacturer or series, and for any change to how all generators work (`runtime/`,
   `schema/`, `tools/`, workflows, the conventions in `CONTRIBUTING.md`). Wait for a maintainer to agree it fits before
   building it. Small doc and tool fixes may go straight to a pull request.
4. **One generator per pull request**, its commit subjects starting with its id (`misumi.hfs.extrusion: ...`) and its
   `generator.toml` version raised (`docs/repository-layout.md`).
5. **A maintainer checks every generator by hand before merge.** Never merge a generator on CI alone, and never mark a
   review as a person's when it was not (`docs/review.md`, `reviewer_kind`).
6. **Pull requests only.** Never push to `main`.
7. **Nothing private in files or commits**: no personal paths or addresses, no development-session links or trailers, no
   tool or AI attribution lines. Use a GitHub noreply address as the commit email.
8. **US English** in docs, messages and comments (center, aluminum, color, catalog, -ize, license as noun and verb). Keep file names and identifiers unchanged; quote published document titles as published.
9. **Geometry is made by SolidCraft only**, from the design's recipe (`docs/designs.md`). Never build a part in Python, never
   commit or hand-edit a `.sc` model. The checker (Python 3.11 or newer, standard library only; `tools/proof` alone uses
   `pypdf`, `pypdfium2`, `pillow` and a headless Chromium) reads the catalog tables on its own and never reads the design's tables.
10. **Defect or detail.** A part that does not match the catalog or is broken is a defect (`bug`, fixed first). A part that
    is correct but simplified, or a wish for another option, is a request (`enhancement`). Parts are simplified on purpose
    where that does not change fit or function; do not add detail the catalog does not give.

## Before you push

```
git config core.hooksPath tools/hooks        # once per clone: lint, privacy and commit-scope on every push
tools/tables <dir>                             # the design tables, from data/
tools/row-check <dir>                          # every design row against data/; a new parameter needs a line in runtime/row_maps/<id>.toml
tools/model <dir>                              # build the design(s) from the recipe(s)
tools/check <dir>                              # a generator change: commit the new checks/<version>/
tools/mass-compare <dir>                       # where the page prints a mass: a second look at the shape, never a check row; a new generator needs
                                               # runtime/mass_maps/<id>.toml, or a line in none.toml there
tools/proof <code> --public                    # the proof page (stays local) and the drawing-free PROOF-<CODE>.md to commit; its summary goes in the pull request
tools/preview <dir> && tools/provenance <dir>
tools/lint && tools/provenance --check && tools/build-index --check && tools/workshop --check
```

## Where things are

`docs/repository-layout.md` (folders, versions, tags, CI), `docs/review.md` (the Reviewed level), `docs/grammar.md`
(ordering-code fields per generator), `docs/designs.md` (designs, recipes, code readers, checkers), `docs/workshop.md`,
`docs/parts-library.md`, `skills/prove-a-part/SKILL.md` (adding and proving one part).
