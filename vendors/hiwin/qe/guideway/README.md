# HIWIN QE quiet low-profile guideway

Version 0.1.0 contains a catalog transcription and an incomplete block recipe.
It is not a usable generator.
Block codes now select their configuration rows; standalone rail codes select the new rail design. Two-block assemblies now select a separate recipe with block centers at one-quarter and three-quarters of the rail length. Single-block assemblies select `qe-single-assembly`, with the block centered on the rail. Separate recipes support one through four blocks; counts above four still refuse insertion. Assembly mounting holes and shoulders are probed independently on each observed body; host verification remains outstanding. No Checked or Reviewed claim is made.

The source is HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-6.
Printed pages 116–118 give 30 block variants across sizes 15, 20, 25, 30 and 35.
`data/blocks.csv` expands merged printed cells; `data/dimensions.csv` records
one row per labeled numeric value. `sources.toml` cites each value.
The Python reader and Rhai catalog validator implement the page 108 grammar and refuses special drawings,
bottom-mount rails without dimensions and invalid mounting combinations.

No geometry, public proof or preview has been built. The independent checker
fails missing measurements for modeled features. Unmodeled G, H2, H3, K1,
K2, L, L1, T and T1 have explicit GAP rows retaining the printed values and
citations; they never count as passes, even if supplied numeric values.
The supplied pages give no density;
mass remains a GAP. Rail cut lengths and end distances need further evidence.
No vendor CAD, photographs, logos or page images are included.

Printed p.114 table 2-6-13 drives the recipe through `data/protection.csv`.
The checker reads a separate transcription in `data/protection_specs.csv`: standard
SS and ZZ/DD/KK lengths for every size and load class. The checker selects
L by protection option and checks the parenthesized maximum separately as
L_max; the latter includes screws and seal lips, rather than the same envelope
as L. These are catalog expectations awaiting independent model measurements.

Rhai validation names the violated ordering rule. Block and rail dispatch now return configurations and metadata; Rhai execution and parity require CI. No built geometry is verified.

The block checker now probes nominal mounting cylinders independently for all
30 block variants: hole diameter, transverse spacing B, edge offset B1, and
longitudinal spacing C on four-hole blocks. Two-hole short blocks require a
centered row. Missing, additional, tilted, or misplaced holes cannot be hidden
by checking only the pattern envelope. Cylinder origins do not establish blind
hole depth. For QEH blind holes the checker now selects the top land and
finite hole floor and uses their measured face distance. Every floor must
respond; missing or incorrect depths fail. QEW through holes do not receive
a blind-depth probe. These probes have synthetic unit coverage only; no built
geometry has been verified.

The block recipe now has 120 configurations: all 30 printed block variants
with SS, ZZ, DD, or KK protection lengths. Nominal mounting bores use the
printed diameter, pattern, and QEH blind depth. Short blocks suppress the
second hole row. The protected bounding box and rectangular rail clearance
are explicitly appearance, approximate: they do not reproduce the flange,
raceway, seal, or end-cap outlines. They must not be used as a finished part.
No fillets are authored, so there are no fillet tangent lengths to fit.
Offline tests check active hole counts, separation, edge margins, positive
cut depths, and clearance from the approximate rail opening for every row.
These tests establish arithmetic constraints only, not successful host builds.

Malformed cylinder inspection data invalidates the entire nominal hole pattern.
Nonfinite coordinates, nonpositive radii, incomplete vectors, and zero axes
leave hole dimensions unmeasured and failing; they cannot produce a matching
subset of holes. Cylinder axis magnitude does not change the measurements.
Synthetic regression tests cover both rail counterbores and block mounting
holes, including suppression of depth probes after an invalid inspection.

The separate `qe-rail` recipe has five size rows and 67 suppressible mounting
stations, each with a nominal through bore and counterbore. Its section is a
rectangular envelope (appearance, approximate); raceways are absent. The
station count uses the printed pitch and nominal E, with the remaining length
split equally between ends. This cut convention is provisional, not a catalog
guarantee. For lengths that cannot satisfy L = 2E + nP, the printed E row
is a declared GAP, since the chapter supplies no cut-end rule. For compatible
lengths, both measured end distances must match the printed E; missing or
incorrect measurements still fail. A complete cut-length ruling remains outstanding.
No fillets are authored in either recipe.

The independent N probe selects both block side faces and both rail-clearance
walls below the rail top. Each measured lateral distance is compared with the
printed N (pp.116–118); the worst residual is retained. Missing replies or an
off-center opening fail. Synthetic tests cover every block size and mounting
variant, an offset opening and missing walls. Host execution remains unverified.

Three- and four-block assemblies use separate recipes, with block centers in equal rail-length cells as a display arrangement. The reader refuses arrangements whose protection envelopes meet or overlap. Profiles remain approximate; this does not establish catalog conformity.

For an offline assembly selection diagnosis, save `inspect.measure` as
`reply.json` and a JSON object mapping recipe selectors (`Rail`, `Block1`,
`Block2`, and so on) to their `model.faces` replies as `faces.json`. Run
`python3 -m vendors.hiwin.qe.guideway.src.diagnose_assembly QEW15CA2R1000ZAP reply.json --faces faces.json`.
The report lists observed bodies, selected bounds, cylindrical walls, rail
measurements, and the finite counterbore-depth requests the checker would send.
It does not execute those requests or establish depth from cylinder origins.
Omit `--faces` for a bounds-only diagnosis. Missing face replies leave bore
measurements unavailable; display names cannot replace recipe selectors.
