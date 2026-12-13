# Check records

The supplied CI feedback reports all 119 QH codes passing with SolidCraft
0.57. This folder does not yet contain the resulting machine-generated check
records. The CI summary alone does not grant the Checked level.

Retain the CI-produced `checks/<version>/` records here, then run
`tools/provenance vendors/hiwin/qh/guideway` and
`tools/provenance --check`. Provenance includes the records, so it must be
regenerated after they are installed. Do not reconstruct measured values from
the summary or from the design tables.

Mass remains a declared GAP, rather than a passing measurement. Public proof
artifacts, drawing overlays and the preview also still require CI generation
and review.
