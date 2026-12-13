# HIWIN WE guideway catalog groundwork

This directory is incomplete and is **registered for development validation only**.
No model, dimensional check or drawing proof has passed. Do not publish it as
Checked. The intended generator id is `hiwin.we.guideway`, version `0.1.0`.

The independent Python reader covers blocks, rails and matched assemblies from
G99TE24-2410 (2024), printed page 62. Data covers all five sizes in the tables on
pages 73–75, protection dimensions on pages 68–69, with the equal-end rail length equation on page 72. Matched-rail counts use canonical Roman numerals (no numeral for one rail);
there is no catalog limit of ten rails. Reinforced cap option RC is accepted
for rails and assemblies, and refused for standalone blocks. Special E parts
are refused because they require a customer drawing. Protection options select the printed overall block length and maximum
envelope on p.69; reinforced cap geometry remains unmodeled. The reader
checks assembly fit against the maximum envelope, including screws and lips. No dimensions are inferred from photographs.

`src/check.py` inventories printed dimensional cells and published masses as
GAPs. Its top-mounted rail checker now probes built body bounds, all bore axes and diameters, row and longitudinal pitch, end distances and every counterbore floor. These probes have offline synthetic fault tests but have not been executed against SolidCraft geometry. The inventory remains GAP until an actual build is measured. No material density has been assumed or fitted.
The data tables preserve thread designations and the catalog's absent K1
values for size 17. Load ratings and rated moments are retained as catalog
metadata, not geometric dimensions.

The `parametric/we-rail` development design covers top-mounted rail lengths from 100–4000 mm whose equal-end holes fit across the five sizes, accuracy C/H/P. Each layout satisfies Eq.2.3 with equal end distances no greater than half the pitch. Printed standard ends are retained where possible. This includes every listed and maximum standard length. It uses rectangular
envelopes and nominal counterbores; raceways, rounds and chamfers are not
modeled. Its reader refuses every other code explicitly. CI has not built it.

Remaining work: full rail, block and assembly recipes and Rhai readers, block and assembly geometry probes,
vector drawing measurements and proof hooks, fillet-fit tests and CI-generated preview. There is no workbench generator in
this worktree to compare against. No manufacturer CAD was consulted.

The separate `parametric/we-bottom-rail` development design covers
integer lengths from 100–4000 mm whose equal-end holes fit with bottom mounting T and accuracy C/H/P (S1 pp.72,75). Two blind
holes per station use the printed S nominal major diameter and h depth from
the underside. Thread helices are not modeled. The independent checker
measures the rail envelope, cylindrical hole walls, pattern and blind floor
depths; mass, thread helices and raceway profiles remain explicit GAPs.
Offline tests cover every configuration and synthetic hole/depth faults.
Neither development design has been built or validated against SolidCraft.

Bottom-mounted rail proof hooks now locate the p.75 schematic end view for all
five sizes. The 0.5 pt outer paths exclude 0.3 pt hidden thread lines. A section
at the end before the first mounting station compares like with like. Notes report separate WR/HR
scales, their ratio and half-stroke uncertainty; the overlay preserves an
isotropic scale. Raceways remain an explicit gap and this is no drawing-match
claim. Top-mounted rail, block and assembly proof views remain unfinished.

Both rail readers consider integer lengths from 100 through 4000 mm
using p.72 Eq.2.3. Configuration rows select the hole-station topology;
reader parameters supply the requested length and equal end distances.
The extra 21_100 row covers two stations at E=25 mm, which no standard-end
row in the previous design represented. Existing standard-length rows stay
unchanged. Geometry
execution and parameter override behavior still require PR CI validation.

Equal-end layouts that touch or cut through an end face are refused. The end
clearance must exceed half the printed counterbore D for top mounting, or half
the nominal thread S diameter for bottom mounting (S1 pp.73,75). This is a
geometric containment condition, not a catalog minimum E. The p.72 constraint
E <= P/2 leaves no alternative symmetric station count in those cases. Custom
end arrangements require agreement with HIWIN. For example, 121 mm size 17
rails have E=0.5 mm and are refused for both mounting types.
