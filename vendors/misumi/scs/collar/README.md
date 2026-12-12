# MISUMI US shaft collar migration audit

This directory is preparation for `misumi.scs.collar`, not an insertable generator.
No manifest, model, dimensional guarantee or Checked status is claimed.

`data/migration.csv` records the supplied exact-code lookup results. Its product
URLs establish ordering-code resolution only. They do not supply dimensions or
establish that an Economy Series part and a US standard part are interchangeable.
`src/migration.py` preserves the mandatory Economy Series refusal and names the
US standard code only when the lookup found one.

The dimensional sources to use are the 2019 US catalogue pages in `sources.toml`.
No Economy Series dimensions, builder, screenshots or check results were copied.
See the root `LANE-NOTES.md` for the unresolved source conflict and remaining work.
