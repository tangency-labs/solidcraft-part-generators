# Workshop generator releases

`tools/workshop` packs each design (`parametric/<design>/generator.toml`) of each
Checked (or higher) generator. The model is never committed: when a release is
packed, `runtime/model.py` builds it from the design's recipe with solidcraft-cli
(`docs/designs.md`), and `tools/workshop --check` checks every other file without
SolidCraft (the recipe must be there). Missing required files refuse the release,
rather than silently omitting a family. The recipe itself is not shipped.

Outputs in `dist/workshop/` are one `<id>-<generator-version>.zip` per package, and
for all packages together `index.json` (every listing, with the zip's link, size and
SHA-256) and `SHA256SUMS` (check downloads with `sha256sum --ignore-missing -c SHA256SUMS`).
Up to v0.5.9 each package also had its own `<id>.json` and `.zip.sha256`; they held
the same data, and the next release would have passed the 1,000 files a GitHub
release can hold.

Each zip contains one `<id>/` folder
with the version-2 manifest, model, optional Rhai script and CSV tables. It also
contains `sources.toml`, a freshly rendered provenance report and the original
cited data under `provenance/data/`. Existing per-configuration source, page and
status entries and table columns are preserved byte for byte; catalog statuses
such as `labelled` in the original data are not promoted to an engine review badge.
No vendor images, logos, host programs or build scripts are included.

Since v0.5.2, `tools/release` also uses `package_files` to put these same package
contents in `Catalog parts/Generators/<id>/` inside the parts-library zip
(the ready-made parts are in the packs beside it).
Installing that library makes the packages available to **Insert From Ordering
Code**; the Parts Library panel hides the package folders. Package ordering-code
prefixes come from the manifest's `[[template]]` patterns and parameter definitions,
not from the package folder name. See [the library layout](parts-library.md#generator-packages).

Archives sort entries, fix permissions and give every entry the same timestamp:
`SOURCE_DATE_EPOCH` if it is set, else 1980-01-01. Generator versions name assets; the repository library
version names the release tag, matching the existing parts-library workflow.
Bump generator versions when their payload changes. Never replace an already
published asset with different bytes at the same version. A new release may pack
the same generator version again with a newer provenance report or preview, so
`SHA256SUMS` belongs to the release it is attached to.

```
tools/workshop --check       # no output files or SolidCraft required
tools/test-workshop          # focused Python unittest checks
tools/workshop --tag v0.1.0  # version must match library.toml
```

The structural validator ports the upstream reader's id, paths, required files,
manifest/script/table byte caps, counts, parameter ranges, row statuses and pages.
It uses the repository's Python template parser. It does not compile Rhai, evaluate
the model, or prove engine equivalence; those remain engine validation tasks.
The `quick` and `generator` workflows run the structural check and unit test; the
release workflow attaches the archives, `index.json` and `SHA256SUMS` alongside the
existing parts-library artifacts.

## Listing choices and upstream dependencies

RFC 0017 section 4.2 has a short listing separate from a package manifest.
The entries of `index.json` are proposed listing submissions plus release metadata, not a
claim to match a finalized Workshop generator schema. They use `kind: generator`,
`id` equal to the folder manifest id, `label` from its name, `licence` as in the RFC,
and `min_host_version` as in upstream-plugins.md. `code.pattern` combines the
host generator's declared regex patterns; `code.examples` includes distinct valid
`codes.txt` lines without their options or rejection lines. These are discovery
metadata; the package's field templates and Rhai remain authoritative for parsing.
Sources use the RFC's title/URL shape with source ids and pages added. Release
metadata records the tag, asset URL, SHA-256 and size. `index.json` holds every
listing; there are no separate listing files. No runtime, capabilities or plugin entry is invented for
the folder engine, which supersedes the RFC's earlier WASM generator sketch.

`ENGINE_MIN_SOLIDCRAFT = "0.55.0"` in `tools/workshop` is the single compatibility
constant for the oldest supported release, the first with the generator engine. The engine
currently reads folders, not zip archives: extract the id folder into the engine's
generators directory or pass its folder path. Workshop downloading, archive
installation and the final generator listing schema still need upstream support.

Once the listing schema is confirmed, publish a version tag, then submit each
entry of `index.json` through the Workshop publisher flow (or an index pull request). Confirm hashes
against the release assets. Listing submission is a maintainer action. The Workshop
owns review, tier assignment and signing of its index snapshot; this repository
produces hashes and an unsigned index, and does not sign or claim Community status.
Later versions require a new release and listing update. The Checked provenance
level describes the recorded host generator checks, not a new engine model check.
