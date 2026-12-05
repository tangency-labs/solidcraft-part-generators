<!-- New generator, manufacturer, series, or a change to how all generators work: link the issue where it was agreed. -->
Issue:

## What changes

## Checklist
- [ ] One generator (or one shared change) in this pull request; commit subjects start with the generator id
- [ ] Every new or changed dimension cites its catalogue page and table (`sources.toml`, `data/*.csv`)
- [ ] No manufacturer CAD, logos, photos or page images; nothing compared against manufacturer CAD
- [ ] `tools/check` passes on the current SolidCraft release and the new `checks/<version>/` files are committed
- [ ] `preview.png` and `PROVENANCE.md` regenerated; `generator.toml` version raised
- [ ] `tools/lint`, `tools/provenance --check` and `tools/build-index --check` pass

## Not guaranteed
<!-- What the generator does not promise: appearance-only shapes, codes not covered. -->
