# Generator packages (data-only generators)

Status: **provisional**. The format is the SolidCraft generator package, `solidcraft-generator/1`, draft v0, specified upstream in
`docs/formats/generator-package.md` and `generator-package.schema.json` of the SolidCraft repository (draft pull request
tangency-labs/solidcraft#23175, part of RFC 0017). This repository does not define a format of its own: it reads that spec, ships
`schema/generator-package.schema.json` (a copy of the draft schema, see NOTICE) and implements the spec in a reference evaluator.
When the spec moves, change the evaluator and the exporter descriptions here; the packages are regenerated, never hand-edited.

A package is one file, `packages/<id>.generator.json`: grammar, tables with `source` / `page` / `status` columns, lookups, variables,
rules, command template, checks, provenance and guarantee level. No code. SolidCraft (later) runs it with `generator.build`; until
then `runtime/package.py` does, over the same JSON.

## What is here

| File | Does |
|---|---|
| `packages/*.generator.json` | the exported packages (committed; CI fails when they differ from the exporter's output) |
| `schema/generator-package.schema.json` | the upstream draft schema, unchanged |
| `runtime/expr.py` | the spec's expression language (section 4): tokenizer and parser written by hand, no `eval`, no `ast`, bounded (512 characters, depth 32, 10000 steps per expression, 1,000,000 per build) |
| `runtime/package.py` | the evaluator (and `x-lists`): grammar tokens, defaults, lookups, vars, rules, steps with `when` / `repeat`, `${}` substitution, checks, limits; plus `validate()` (schema, expression names and order, RFC 0019 examples, steps) |
| `runtime/package_export/<id>.py` | the per-generator export description (hand-written): what the Python logic is, said declaratively |
| `tools/export-package GENERATOR_DIR --out packages` | writes the package; `--check` validates and fails on a stale or orphaned file |
| `tools/package-equiv [GENERATOR_DIR ...]` | for every code in `codes.txt` (and a seeded sweep) the package must give the Python generator's command list, and refuse what it refuses; `--build` also builds both with solidcraft-cli |

```
tools/export-package                       # rewrite packages/
tools/export-package --check               # CI: packages are current and valid
tools/package-equiv                        # cheap equivalence, no SolidCraft
tools/package-equiv --build --record DIR   # on a build host: volume / bbox / faces of both, the Python spec check on the package-built part
```

`--build` needs solidcraft-cli, so it runs on a build host (in CI, on the runner), not on a laptop by default. `--record` writes `checks/<ver>/package-measured.json` (volume,
bounding box, face count per code as SolidCraft built the package), which `tools/export-package` puts into the package `checks`.

## How a generator maps to the format

* **Grammar**: `alternatives` of tokens (`lit`, `enum`, `int`, `decimal`, `chars`, `optional` with `default`, `flags`). The
  RFC 0019 regexes stay in `declares.matches` as search hints; `validate()` requires every `examples` code to parse and every
  `negative` code to be refused.
* **Tables**: `data/*.csv` rows with their provenance columns, typed (`text`, `number`, `list`, `points`). Where the format has no
  loops or list building, the exporter adds derived columns (outline polygons, fillet references, void paths, bore and tap points per
  profile; the T-nut section polygon per type) computed from the same row by the Python generator's own geometry; the row's `note`
  says so. The number a derived column comes from stays in the row.
* **Lookups / defaults / vars / rules**: the spec's pipeline. A constant such as `params.plan` is looked up through a `defaults`
  constant used as the key.
* **Steps**: the Python command list as a template. Parts that depend on the code are `when` / `repeat` steps (extrusion wrench holes);
  profile-dependent counts (voids, bores, tapped bores) are a fixed number of `when` steps over derived columns.
* **Provenance**: `sources` from `sources.toml`, `guarantee` from the generator's level (`tools/provenance` rules), the review
  evidence under `x-generator`.

## Native parametric source export

`tools/export-package --parametric <generator-folder> ...` exports the bearing
accessory generators' native `solidcraft-generator/2` manifests, per-row source
metadata and CSV tables. Add `--check` to compare these source artifacts without
changing them. Each generator provides `parametric/pkgfiles.py:write(package,
folder)`; the exporter validates its field templates and uses repository-local
scratch space. Building the configured `.sc` model remains the job of
`parametric/build.py` on a SolidCraft worker.

This source export does not assign a Checked badge or publish an index entry.
The existing legacy JSON export and catalogue index retain their check-result
requirements. After SolidCraft checks are available, regenerate provenance and
the index with the usual tools.
