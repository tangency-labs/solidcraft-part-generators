# The parts-library release (SolidCraft parts index, Workshop)

SolidCraft's Parts Library panel and the Workshop (workshop.solidcraft.io) list parts libraries from the community index
`tangency-labs/solidcraft-parts`. A library there is a GitHub release `.zip` in the author's own public repository plus one manifest
file in the index (`libraries/<publisher>/<library>.json`); the Workshop reads the index every hour and lists the library under
`/part/<publisher>/<library>`. It does not copy the zip: clients download the release asset and check its SHA-256.

This repository ships such a release, in two kinds of files:

- **The library**, `part-generators-<version>.zip`: the generator packages, under `Catalog parts/Generators/`, and one
  ready-made design (`.sc`, no STEP file) of each generator (the middle code of `codes.txt`). This is the one listing in the index. Installing it makes
  the packages available to **Insert From Ordering Code**; the Parts Library panel hides package folders and shows the parts. Host-side Python checkers and build scripts are not shipped.
- **The packs**, `catalog-parts-<pack>-<version>.zip`: every valid code of every Checked (or higher) generator's `codes.txt` as a
  native design and a STEP file, each spec-checked on the file shipped. They are downloads on the same GitHub release and are not
  listed. `release-packs.toml` says which series go into which pack; every generator is in exactly one.

Up to v0.5.9 one zip held both.

## Limits of one library

SolidCraft sets these for an installed library, and `runtime/release_packs.py` repeats them. `tools/release` refuses a file over any of them:

| Limit | What SolidCraft does over it |
|---|---|
| 20,000 zip entries, folders included | refuses to install the library (v0.5.9 has 25,706) |
| 4 GiB unpacked | refuses to install the library |
| 256 generator packages | offers the first 256 and leaves the others out without a message |

A release file on GitHub may have at most 2 GiB, and a release at most 1,000 files.

## Make a release

```
tools/release                 # -> dist/part-generators-<version>.zip, .zip.sha256, -card-<version>.png, dist/tangency-labs/part-generators.json
tools/release --packs         # the packs, with their families and codes; builds nothing
tools/release --pack bearings-motors   # -> dist/catalog-parts-bearings-motors-<version>.zip and .zip.sha256
tools/release --summary dist  # size, entries and time of every file; fails when one is missing or a part's generator is in none
tools/release --keep          # also keep the unpacked folder to look at
tools/release --tag v<version> --notes dist/release-notes.md  # notes only, from committed tags
```

- The release pull request may add `release-notes/v<version>.md`: what changed for users, in a few plain bullets (new
  families, codes that moved, corrected catalog values). The notes open with it under "What changed", read from the tagged
  commit; the per-generator version and code counts follow.
- Before the release, run the workflow `saved parts` (`.github/workflows/held-parts.yml`, `tools/held-parts`) with the last release as
  `old_ref`: parts saved with it must rebuild unchanged, by center of mass too. Corrections that saved parts get as well are named with
  their volume change in `release-notes/held-<last release>.txt`; any other change fails.
- `library.toml` holds the library's id (`tangency-labs.part-generators`), name, license, description, tags and `version`.
  Bump `version` for every release; the tag is `v<version>`.
- `tools/release` refuses when any packed code fails its spec check, when no generator is Checked, when the folder breaks the
  index's rules (package files confined to package folders, no symbolic links), or when the manifest does not match
  `schema/parts-library.schema.json` (a copy of the index's schema).
- The zip is reproducible: sorted entries, one fixed timestamp for all (`SOURCE_DATE_EPOCH` if it is set, else 1980-01-01).
- `min_solidcraft` is the SolidCraft release the designs were built and checked with (`SC_VER`).
- `.github/workflows/release.yml` does the same on a pushed tag: the library and the packs in jobs of their own, at most three
  packs at a time. Only when all of them pass does it attach the zips, their `.sha256`, the manifest and the card picture to the
  GitHub release.
- A pack must stay well under 2 GB and 5 hours (a job may run 6). When one grows too large, move some of its series to a new
  `[[pack]]`. A new MISUMI series needs a line in `release-packs.toml`; without it `tools/release` and the tests refuse.
- Before a tag, start the `release` workflow by hand on `main`: it builds, checks and packs the release the same way and
  publishes nothing. It also builds one packed part of every generator again, one after another, and compares them
  (`tools/release-compare`): spec check, hole count, measured body and STEP geometry must be the same.
  A library with more than 256 generator packages stops a release before it builds anything; a rehearsal packs it all the same,
  runs to its last step and fails there with the reason.
- The card picture (`library.toml` `card` = `library-card.png`) is what SolidCraft's 'Find libraries…' panel shows on the
  library's card. It is our own render: `tools/card` builds it from three generators' `preview.png` (an extrusion, a
  bracket and a nut, 512x256); rerun it when one of those previews changes. `tools/release` attaches it as
  `part-generators-card-<version>.png` and pins it in the manifest as `release.artwork` (asset, sha256, size, width,
  height). It must be a PNG of at most 256 KiB and 64 to 1024 pixels a side (`runtime/card.py`, the index's limits);
  `tools/lint` checks it. `tools/release --open-index-pr` leaves the picture out of the listing until the index's own schema
  has that field. It updates only an open pull request that changes nothing but our listing file; a change to the index
  itself is a pull request of its own.

Layout of the zips:

```
catalog-parts-<pack>-<version>.zip
└── Catalog parts/
    ├── README <pack>.md  LICENSE
    └── <Vendor>/<SERIES> <generator>/
        └── <code>.sc  <code>.step  ...  README.md (its PROVENANCE.md)  preview.png (optional)

part-generators-<version>.zip
└── Catalog parts/
    ├── README.md  LICENSE
    ├── <Vendor>/<SERIES> <generator>/   one part, laid out as in a pack, without the STEP file
    └── Generators/<id>/
        ├── generator.toml
        ├── generator.rhai (when used)
        ├── <design>.sc
        ├── tables/*.csv
        ├── sources.toml
        ├── PROVENANCE.md
        └── provenance/data/*.csv
```

## Generator packages

`tools/release` builds each eligible design from its recipe, then uses `tools/workshop`'s `package_files` to collect the
same files as the standalone Workshop archive. There is one folder per package manifest under
`Catalog parts/Generators/<id>/`; `<id>` is the design package's `generator.toml` id, not the host generator's dotted id.
A host generator with several designs can ship several packages. Duplicate package ids refuse the release.

The package manifest names its built `.sc` model and optional Rhai code reader; `tables/*.csv` are the design's configuration
tables. `sources.toml`, a freshly rendered `PROVENANCE.md`, and the original cited CSV tables under `provenance/data/` provide
source notes. Recipes, Python checkers and build scripts stay in the repository. The model is built for the release and is
never committed.

A package's ordering-code prefixes come from its `generator.toml` `[[template]]` patterns and parameter definitions, not
from its package id or folder name. These templates and the Rhai code reader define how ordering codes are parsed; the
host generator's declared regex patterns supply separate Workshop discovery metadata.

Contributors can check eligible packages locally without SolidCraft or output assets:

```
tools/workshop --check
```

This validates source packages for Checked (or higher) generators: manifests, paths, required files, templates, tables,
limits and unique package ids. Manifests and each configuration CSV are limited to 256 KiB; scripts to 32 KiB.
Each package allows at most 5,000 row entries and 64 parameters, with types choice, map, int, decimal or text
(text maximum length 128). Table names use letters, digits and underscores and start with a letter or underscore.
Package IDs must be unique and contain 3 to 64 lowercase letters, digits or hyphens.
Package files allow only .toml, .rhai, .csv, .sc and .md extensions and no symbolic links, including links
within the source package or its source notes. The designated recipe JSON is checked as source but never shipped. It requires the model recipe but permits the built `.sc` model to be absent, reporting models
that will be built during release packaging. It does not compile Rhai, evaluate geometry or replace the inserted-part spec
checks performed by `tools/release`. See [Workshop generator releases](workshop.md) for standalone package assets.

## List it

The repository is created under `raykholo` and transferred to the `tangency-labs` organization before anything is listed.
The index's CI checks that `repo` is a public repository owned by `publisher`, and a library's id (`<publisher>.<library>`)
never changes once listed, so `library.toml` already names `tangency-labs`: the id is `tangency-labs.part-generators`.
Once the transfer is done and at least one generator is Checked:

1. Push tag `v<version>`; the release workflow publishes the release.
2. Fork `tangency-labs/solidcraft-parts`, add the release's `part-generators.json` as
   `libraries/tangency-labs/part-generators.json`, open a pull request. CI there downloads the asset and checks its hash and
   contents; a maintainer reviews the provenance.
3. Every later release: bump `version` and tag. Once the listing tracks the latest release (tangency-labs/solidcraft-parts
   pull request #5: `"release": {"track": "latest", "asset_glob": "part-generators-*.zip"}`), that is all: the index's
   hourly Resolve workflow checks the new release exactly as a pinned one and lists it, with no pull request, and the steps
   below only confirm it. For a pinned listing there is ONE open listing pull request, updated in place: the release
   workflow (`tools/release --open-index-pr`, with the repository secret `PARTS_INDEX_TOKEN`: a token that can push a
   branch to tangency-labs/solidcraft-parts) adds a commit that changes `release` to the new manifest on the branch of the
   open pull request that pins the listing, whatever that branch is called, so the pull request keeps its number and its
   review. Only when none is open does it open one, on branch `<library>-listing`. Without that secret the step fails and
   prints the command to run by hand. Before packing, `tools/release --check-index` refuses a new release while the index
   lists an older one than the newest published release and the open listing pull request does not list it either.

## Move to tangency-labs

**Who does what**
- The repository owner starts the transfer (Settings, Transfer ownership, new owner `tangency-labs`).
- An owner of the `tangency-labs` organization accepts it. The organization must allow repositories to be transferred in,
  and the transferring account needs permission to create repositories there.

**What changes**: nothing in the files. `library.toml` already names `tangency-labs` as publisher and
`tangency-labs/solidcraft-part-generators` as repo and homepage, and the release workflow reads both from it.

**What carries over by itself**
- Issues, pull requests, releases, tags and Actions history move with the repository. GitHub redirects the old URLs and
  `git` remotes; update local remotes anyway.
- The workflows use only the built-in `github.token`; there are no repository secrets to recreate.

**What to set up after**
- Branch protection on `main`: require the `quick` and `privacy` checks, and turn on "Require review from Code Owners".
- `.github/CODEOWNERS`: add the organization's maintainers or a team.
- Run the release workflow once on a test tag before the first real `v<version>` tag (it refuses while no generator is
  Checked).

Release notes compare the requested tag with the nearest reachable earlier release tag
(`vX.Y.Z`), excluding generator tags. Each changed generator lists its old and new
versions, counts of valid code entries added and removed, and package IDs added or
removed. Options distinguish code entries; comments, duplicates, and rejected codes
do not affect the counts. Unchanged generators share one summary line. With no
previous release tag, every generator is listed. Notes use committed catalog files,
so working files and commit author information do not enter the release body.
