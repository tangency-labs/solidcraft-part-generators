# solidcraft-part-generators: instructions for agents

Catalogue part generators for SolidCraft: an ordering code in, a native SolidCraft design out, every dimension cited to the
manufacturer's published catalogue. Humans start at `README.md` and `CONTRIBUTING.md`; this file is the short form for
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
8. **UK English** in docs, messages and comments (catalogue, aluminium, licence), matching SolidCraft.
9. Python 3.11 or newer, standard library only.
10. **Defect or detail.** A part that does not match the catalogue or is broken is a defect (`bug`, fixed first). A part that
    is correct but simplified, or a wish for another option, is a request (`enhancement`). Parts are simplified on purpose
    where that does not change fit or function; do not add detail the catalogue does not give.

## Before you push

```
git config core.hooksPath tools/hooks        # once per clone: lint, privacy and commit-scope on every push
tools/check vendors/<vendor>/<series>/<generator>   # a generator change: commit the new checks/<version>/
tools/preview <dir> && tools/provenance <dir>
tools/lint && tools/provenance --check && tools/build-index --check && tools/export-package --check
```

## Where things are

`docs/repository-layout.md` (folders, versions, tags, CI), `docs/review.md` (the Reviewed level), `docs/grammar.md`
(ordering-code fields per generator), `docs/parametric-runtime.md`, `docs/generator-package.md`, `docs/workshop.md`,
`docs/parts-library.md`.
