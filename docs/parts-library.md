# The parts-library release (SolidCraft parts index, Workshop)

SolidCraft's Parts Library panel and the Workshop (workshop.solidcraft.io) list parts libraries from the community index
`tangency-labs/solidcraft-parts`. A library there is a GitHub release `.zip` in the author's own public repository plus one manifest
file in the index (`libraries/<publisher>/<library>.json`); the Workshop reads the index every hour and lists the library under
`/part/<publisher>/<library>`. It does not copy the zip: clients download the release asset and check its SHA-256.

This repository ships such a release. The generators themselves (Python, host-side) never go in it: the index allows parts,
pictures and notes only, never programs or scripts. What goes in is their output, every valid code of every Checked generator's
`codes.txt`, as a native design and a STEP file, each spec-checked on the file shipped.

## Make a release

```
tools/release                 # -> dist/part-generators-<version>.zip, .zip.sha256, -card-<version>.png, dist/tangency-labs/part-generators.json
tools/release --keep          # also keep the unpacked folder to look at
```

- `library.toml` holds the library's id (`tangency-labs.part-generators`), name, licence, description, tags and `version`.
  Bump `version` for every release; the tag is `v<version>`.
- `tools/release` refuses when any packed code fails its spec check, when no generator is Checked, when the folder breaks the
  index's rules (no scripts, no symbolic links, at least one part), or when the manifest does not match
  `schema/parts-library.schema.json` (a copy of the index's schema).
- The zip is reproducible: sorted entries, the commit time as every timestamp.
- `min_solidcraft` is the SolidCraft release the designs were built and checked with (`SC_VER`).
- `.github/workflows/release.yml` does the same on a pushed tag and attaches the zip, its `.sha256`, the manifest and the
  card picture to the GitHub release.
- The card picture (`library.toml` `card` = `library-card.png`) is what SolidCraft's 'Find libraries…' panel shows on the
  library's card. It is our own render: `tools/card` builds it from three generators' `preview.png` (an extrusion, a
  bracket and a nut, 512x256); rerun it when one of those previews changes. `tools/release` attaches it as
  `part-generators-card-<version>.png` and pins it in the manifest as `release.artwork` (asset, sha256, size, width,
  height). It must be a PNG of at most 256 KiB and 64 to 1024 pixels a side (`runtime/card.py`, the index's limits);
  `tools/lint` checks it.

Layout of the zip:

```
part-generators-0.1.0.zip
└── Catalog parts/
    ├── README.md  LICENSE
    └── <Vendor>/<series> <generator>/   <code>.sc  <code>.step  ...  README.md (its PROVENANCE.md)  preview.png
```

## List it

The repository is created under `raykholo` and transferred to the `tangency-labs` organisation before anything is listed.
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
- An owner of the `tangency-labs` organisation accepts it. The organisation must allow repositories to be transferred in,
  and the transferring account needs permission to create repositories there.

**What changes**: nothing in the files. `library.toml` already names `tangency-labs` as publisher and
`tangency-labs/solidcraft-part-generators` as repo and homepage, and the release workflow reads both from it.

**What carries over by itself**
- Issues, pull requests, releases, tags and Actions history move with the repository. GitHub redirects the old URLs and
  `git` remotes; update local remotes anyway.
- The workflows use only the built-in `github.token`; there are no repository secrets to recreate.

**What to set up after**
- Branch protection on `main`: require the `quick` and `privacy` checks, and turn on "Require review from Code Owners".
- `.github/CODEOWNERS`: add the organisation's maintainers or a team.
- Run the release workflow once on a test tag before the first real `v<version>` tag (it refuses while no generator is
  Checked).
