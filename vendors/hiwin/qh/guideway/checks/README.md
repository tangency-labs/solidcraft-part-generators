# Check records

All 119 QH codes passed with SolidCraft 0.57 at an earlier revision. This folder
does not yet contain the machine-generated check records, and a CI summary alone
does not grant the Checked level.

Use records from the exact revision being reviewed. The earlier passing run
does not validate the subsequent reader changes or the per-hole counterbore and
mounting-hole depth checks. Keep the model, measurement records and public
proofs from the same revision together; a passing insertion summary is not a
substitute for those artifacts.

Retain the CI-produced `checks/<version>/` records here, then run
`tools/provenance vendors/hiwin/qh/guideway` and
`tools/provenance --check`. Provenance includes the records, so it must be
regenerated after they are installed. Do not reconstruct measured values from
the summary or from the design tables.

Mass remains a declared GAP, rather than a passing measurement. Public proof
artifacts, drawing overlays and the preview also still require CI generation
and review.
