# misumi.hfs.extrusion: MISUMI aluminum extrusions, 5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525, 2550, the other shapes of p.2689, the milled HFSP5 of p.2690 and the 6 series 3030, 3060, 3090, 30120, 6060, 6090, 60120, 5050, 50100, 100100 and 606030

Type the ordering code, get the part: `HFS5-2020-497.5-TPW-LEV-REH` inserts a 497.5 mm MISUMI 5 series 2020 extrusion, tapped
at both ends, with three vertical wrench access holes at the left end and three horizontal ones at the right, as a native,
parametric SolidCraft design. `HFS5-2040-1000-LTP-RTP` inserts the two-slot 2040 profile, tapped at both ends (two M5 holes per
end), `HFS5-4040-500-TPW` the 40 x 40 profile with two slots on each side and four bores (four M5 holes per end), and
`HFS5-2060-500` / `HFS5-2080-500` the 20 x 60 and 20 x 80 profiles (three and four slots on each long face, three and four bores), and `HFS5-4060-500` / `HFS5-4080-500` the 40 x 60 and 40 x 80 profiles (two cavities and four bores; three cavities and eight bores), and `HFS5-2525-500` / `HFS5-2550-500` the 25 x 25 and 25 x 50 profiles (one slot on each face, corner hollows and an O6.8 bore with four small holes; the 2550 adds a central cavity and a second bore).
`HFSP5-4040-500` inserts the milled 4040 (the HFS5 section with its two faces at the ends of T milled by 0.4 mm), and
`HFS6-3030-500` inserts the 6 series 30 mm square with slot 8 (four slots, an O6.8 center bore and four O4.2 corner holes).
Every number comes from the MISUMI FA catalog (2014, pages 2-529 and 2-530, the 6 series page 2-571 and the alteration pages 2-755 to 2-760; for the
2060, 2080, 4060, 4080, 2525 and 2550, the 2019 US edition, page 2688) and is cited in `sources.toml`.

This generator models the **2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525 and 2550 profiles**, the six other shapes of the 2019 page 2689 and the **6 series 3030, 3060, 3090, 30120, 6060, 6090, 60120, 5050, 50100, 100100 and 606030**. The other 6 series size (30300) and the other types are refused as not modeled (lists in the sections on the 3030 and on the six larger sizes). On the 2040, 4040,
2060, 2080, 4060 and 4080, wrench access holes are valid alterations that are refused as not modeled (the catalog shows where they go on a one-slot section
only), and `HFSY5` is refused because p.530 does not list it. The 2060, 2080, 4060 and 4080 are sold as `HFS5` and `KHFS5` only (page 2688
lists no other type for them: `HFSB5`, `NFS5` and `CAF5` are refused as not sold); the 2525 and 2550 are sold as `HFS5`, `HFSB5`, `KHFS5` and `KHFSB5` (4000 mm only), `NFS5`, `CAF5` and `HFSY5` refused. **The 2525 carries a declared source conflict** in its printed area (320 mm²), mass (0.81 kg/m) and, by 29 mm⁴, its moments: the drawn section is 302.9 mm² (`data/conflicts.csv`, `sources.toml` row 6005). **The 4040 carries a declared source conflict:** MISUMI's printed area (472 mm²) cannot be reached
with its printed dimensions and printed moments at once. The part follows the dimensions and moments. The area and mass rows show as
`CONFLICT`, are never counted as passes, and fail if the conflict ever stops being real (`data/conflicts.csv`, the 4040 proof).

The generator has four pieces. Read them in this order.

| Piece | Where | What it does |
|---|---|---|
| 1. Code reader | `parametric/hfs-extrusion/generator.toml`, `generator.rhai`, `tables/` | SolidCraft runs it: an ordering code becomes a configuration row and parameter values, or a refusal that says why |
| 2. Design | `parametric/hfs-extrusion/hfs-extrusion.recipe.json` | the SolidCraft commands that make the parametric model (`tools/model` builds `hfs-extrusion.sc` from it) |
| 3. Sources | `data/*.csv`, `sources.toml` | every number, with its page and how it was read |
| 4. Checker | `src/` | reads the code and the catalog tables on its own and measures the part SolidCraft inserted |

## 1. The ordering code and its reader

```
[K]<type>5-<2020|2040|4040|2060|2080|4060|4080|2525|2550>[-<length>][-<alteration>]...
[K]<HFS6|HFSB6|CAF6|HFSY6>-3030[-<length>][-<alteration>]...        (the 6 series, below)
```

| Field | Allowed values | Source |
|---|---|---|
| `K` prefix | fixed length: 1000 or 4000 mm, no alterations | S1 p.529 |
| type | `HFS5` `HFSB5` `CAF5` `HFSY5` (2020 only: p.530 lists no `HFSY5`; 2060, 2080, 4060 and 4080: `HFS5` only, p.2688): material and finish only, the section is the same. Other 5 series types of the catalog (`NFSF5`, `HFST5`, `HFSR5` ...) are different sections and are refused as not modeled. `NFS5` and `NFSB5` (the same sections in A6063S) are in the 2014 catalog only: they are refused as not sold on MISUMI US, and the message names the `HFS5` or `HFSB5` to use | S1 p.529 |
| length | 50 to 4000 mm in 0.5 mm steps; tolerance ±0.5, or ±0.2 with `SC` (L ≤ 1500) | S1 p.529, S5 |
| `LTP` / `RTP` / `TPW` | end tapping, left / right / both ends: M5, depth 15, in each bore (one on the 2020, two on the 2040, four on the 4040, three on the 2060, four on the 2080, four on the 4060, four on the 4080; the 2525 and 2550: M8, depth 24, one hole on the 2525 and two on the 2550) | S2 p.757 |
| `<L\|R><C\|W\|E><H\|V\|P>` | wrench access holes at the left or right end: one, two or three holes, horizontal, vertical or crisscross. Crisscross (`P`) drills both directions at the same positions, as the p.759 drawings of LCP, LWP and LEP show. First hole 10 mm from the end, then 20, then 20; diameter 7.35 | S3 p.759 |
| `FL` / `FR` | moves that end's wrench holes 3 mm toward the end; only together with a wrench hole code for that end | S5 p.755, S3 p.760 |
| `SC` | high precision cut: tolerance only, no geometry | S5, S2 |
| refused, with a message | `LHP` / `RHP` / `HPW` heli-coil tapping, `CW` chamfer, `AV<n>` added wrench holes, 45 degree cuts and the other S5 alterations; wrench codes on the 2040, 4040, 2060 and 2080; codes the p.759 / p.760 tables print a dash for, refused as not offered (below); the 6 series types and sizes other than the 3030 | S2, S3, S5 |

`generator.toml` holds the code template, `{part_type}\-{profile}[\-{length}][\-{alts}]`. `generator.rhai`
(`resolve`) checks the fields against `tables/` and returns the configuration row (`2020`) and the parameter values: `length`,
`tap_l`, `tap_r`, `wl_rows` / `wl_dir` / `wl_shift` and the same for the right end, and the wrench hole diameter. It also
writes the part number and the description, which names the source page, links MISUMI's product page and says which values
are measured from the drawing. `tables/` is written from `data/` by `tools/tables`, never by hand.

## The other shapes (2019 US catalog p.2689): a second design

`HFS30A5-20-500`, `HFS45A5-20-500` and `HFS60A5-20-500` (two slot faces at 30, 45 and 60 degrees, `HFS__A5` with the angle filling the
blanks), `HFS5-404020-500` (an L of two 20 wide legs closed by a diagonal web), `HFSR5-404020-500` (the same with an R20 arc and two
cavities) and `HFSR5-2020-500` (a 20 x 20 with an R15 arc and one cavity, an O3.3 bore) are the six shapes of page 2689. Their sections
are not slot-cell profiles, so they are the generator's second design, `parametric/hfs-other-shapes/` (its own template
`[K:fixed]{part_type}-{size}[-{length}][-{alts}]`, reader, tables and recipe; for one code exactly one design accepts it). The profile
keys are `30A20`, `45A20`, `60A20`, `404020`, `R404020` and `R2020` (the type's own marks and the size).

- **Where the numbers are.** `data/shape.csv` is a table of boundary elements (lines by normal angle and distance from the bore axis or
  the center of the square, circle arcs, and lines parallel to a slot flank at the shared 1.5 web), each row with its status (printed,
  measured, back-solved) and a note; `src/free.py` joins them (rounding each junction) into closed loops. The slot is the shared one
  (mouth 6, lip 2, cavity 12, depth 6, groove 0.3 at 120 degrees, R0.3). The recipe's sketches are written from those loops.
- **Printed beats drawn.** The 30A and 45A drawings sit about 0.5 mm off their printed base-to-bore height 10, and the 30A shows 25.4
  degrees where 30 is printed: the printed numbers are followed (sources.toml 6002). The 45A slot face keeps its drawn distance.
- **Back-solved (ruling D).** The 45A left wall's inner face (8.0, drawn 8.113) and the 30A cap's inner face (8.023, drawn 8.187)
  are fitted to the printed area within the drawing uncertainty (0.165 mm).
- **Declared source conflicts** (`data/conflicts.csv`, shown as `CONFLICT`): the 404020's printed area 429 and mass 1.16; the 45A's
  printed Ix and Iy; the R2020's printed area 153, mass 0.42 and moments. For each, the tool in the row shows what moving every
  drawn-only dimension within the uncertainty can and cannot reach.
- **Not modeled.** Wrench access holes (refused); `KHFSR5-404020` (the fixed length table has no such row). End tapping on the R2020 is
  M4 depth 12 in its ringed O3.3 bore (2014 p.757). End tapping on the
  others is M5 depth 15 on the ringed bores, from the 2014 table (S2), like the 2060 and above. Only `HFS5`, `HFSR5` and `HFS__A5`
  are sold (A6N01SS-T5, clear anodize, one merged cell on the page); the density of this page's figures is its own group (data/materials.csv).

## The milled HFSP5 (2019 US catalog p.2690)

`HFSP5-2020-500`, `HFSP5-4020-300-LTP`, `HFSP5-404020-150`: the HFS5 sections with the two faces at the ends of T milled. Sixteen sizes: 2020, 4020, 2040, 2525,
5025, 2550, 6020, 2060, 8020, 2080, 4040, 6040, 4060, 8040, 4080 and 404020. One type, `HFSP5` (no `K` fixed lengths, no other type), length 100 to 3000 mm in 0.5 mm
steps. The data is `data/milled.csv` (size, the HFS5 section it is cut from, the milled axis, A, T); the depth 0.4 is one value in `data/series-common.csv` (`mill_d`,
ruling E), read by every section it applies to.

- **Printed** (S35 p.2690): the sizes with their T (the 20 mm sizes 19.2, the 25 mm 24.2, the 40 mm 39.2) and A, the tolerance of T (+-0.05 in the table, +-0.1 in
  the note: the table is used and the difference is recorded, row 8006), the milled lip 1.6 of the slot detail, the length range, the alterations. The section drawing
  is not scaled.
- **Derived, not printed**: the milled depth 0.4 = (size - T) / 2 on every size (the lip 2 less the printed 1.6 gives the same 0.4): one value, never tuned (row 8004).
  Every other dimension is the HFS5 section's own, at its shared values.
- **Modeled**: the HFS5 section cut by the two milling planes, exactly (`src/profiles.py` `clip_loop`): the R1 corner rounds are cut through, the R0.3 lip-tip
  rounds of the slots on a milled face are gone, nothing else reaches the strips (`inner_clear` checks every size). In the design, four boxes (`MillTop`,
  `MillBottom`, `MillRight`, `MillLeft`; the 404020's two in the second design) are cut by rules that read the code's two switches. End tapping `LTP` `RTP` `TPW` as the
  HFS5 section of the size.
- **Orientation**: the six horizontal sizes (4020, 6020, 8020, 5025, 6040, 8040) keep their HFS5 section's axes: the milled faces are the ones at the ends of T, with
  T along the model's Y for them (row 8009). The page's drawing is not scaled, so which way a size lies on the page is not a dimension.
- **Not modeled** (valid catalog codes, refused with "not modeled"): the counterbore `Z5` / `Z6` with `XA` to `XE` (the page prints the diameters and the position
  range, not the depth or what it passes), the wrench hole drilling `D7` with `AV` to `EV` (8008). `K` types, and every HFS5 alteration the page does not list (`LCH`,
  `SC`, ...), are invalid.
- **No printed area, mass or moment**: the page prints none, so section 4 of the proof sheet (`tools/proof HFSP5-4040-500`, `HFSP5-404020-500`) has no independent row: it
  has one consistency row, the base HFS5 section's printed area less the strip our exact clip removes, marked not independent (a declared conflict of the base carries
  over). The checker compares SolidCraft's measured end face, volume and polar moment with the exact clip, and T, A and the milled lip 1.6 with the printed values.
  No back-solve and no declared conflict.
- **Proof sheet drawings**: the page draws four schematic sections (no scale; T vertical, A horizontal; the milled faces blue). The ones that follow a size's own shape
  (2020, 2525, 2040, 404020) are the overlay for that size; the others (4040 and the rest, and 4020, which the page draws on its side) are overlaid on their HFS5
  section's drawing with the two milled faces listed as excluded places. The page's drawings are about 2 to 7 % off the printed A : T, so their distance is not held
  to half the line width.

## The 6 series 3030 (2014 catalog p.2-571)

`HFS6-3030-500`, `HFSB6-3030-500` (black anodize), `CAF6-3030-500` (clear coating) and `HFSY6-3030-500` (baked paint, yellow), fixed lengths `KHFS6-3030-1000`
and `-4000` (the other three types: 4000 only). The 3030 is a 30 square with one slot (8 wide, slot depth 9) in each face, an O6.8 center bore and four
O4.2 corner holes 23.2 apart, so it is a section of the second design (`parametric/hfs-other-shapes/`, shape 7, profile key `3030`): four plain faces in
`data/shape.csv`, each rounded R2 at the corners and carrying one slot, and its own series values in `data/series-common.csv` (ruling E: the 5 series
rows now name the profiles they apply to, and the 6 series rows are the 3030's own, never the 5 series numbers).

- **Printed** (S34 p.571): the 30 square, 4-R2, slot mouth 8, lip 2, cavity 16.5, depth 9 (7 under the lip plus the lip 2), core 12, O6.8, 4-O4.2 at 23.2, and
  the table's area 333 mm2, mass 0.9 kg/m, Ix = Iy = 2.83 x 10^4 mm4.
- **Drawn, not dimensioned**: the slot floor half width 4.587 (the wall end 5.337 follows at the 45 degree flank) and the R0.3 lip-tip rounds, read from the vector
  drawing to 0.001 mm (sources.toml 7003). This page draws the floor flat and prints no slot bottom.
- **Slot-floor groove**: 0.3 deep at 120 degrees, printed on the 2019 US page of every 6 series size (p.2723 for the 3030; 7010).
- **Printed beats drawn**: the drawn corner holes are 23.25 apart, the printed 23.2 is used (7007).
- **No back-solve, one declared conflict**: the section has 331.72 mm2 (-0.38 %, 0.28 mm2 below the 0.3 % band; 332.35 without the grooves), Ix = Iy 28400 mm4
  (+0.35 %, inside the 1 % band) and, at the pooled 2.703 g/cm3 of A6N01SS-T5, 0.897 kg/m (7005).
- **End tapping**: M8, depth 24, one hole per end in the center bore only (S2 p.757); the corner holes are not tapped. Heli-coil tapping and wrench access holes are refused.
- **Not modeled** (valid catalog codes, refused with "not modeled"): the types NEFS6 and NEFSB6 (no corner holes), GFS6 (high rigidity), NFSL6, HFSL6
  and HFSLB6 (light), NFS6 and NFSB6, and the flat-sided, one-sided and other types of p.572 (sources.toml 7009).

## The 6 series 3060, 3090, 30120, 6060, 6090 and 60120 (2014 catalog p.2-573, p.2-575, p.2-576, p.2-577)

`HFS6-3060-500` (also `HFSB6`, `CAF6`; `KHFS6-3060-1000` and `-4000`, `KHFSB6` / `KCAF6` 4000), `HFS6-3090-500`, `HFS6-30120-500` (p.576), `HFS6-6060-500` (also
`HFSB6`, `CAF6`; p.575), `HFS6-6090-500` and `HFS6-60120-500` (p.577), each with its `KHFS6-...-4000`. Same slot, corner round, bore and tapping as the 3030; each
is a section of the second design (shapes 8 to 13), the section being a `data/shape.csv` loop table: four faces carrying the slots, plus the central cavity
read from the page's vector drawing (the pipeline is `runtime/proof/pdfvec`: the stroked outline, scaled from the printed section size, merged into lines, R and
three-point arcs, every wall snapped to the 0.016 mm grid when within 0.03 mm). Walls beside a slot are the slot outline offset inward by the series web 2.0 (`web6`);
the bore cores are R6 arcs about each O6.8 bore; on the 6060 and 6090 the bore is a keyhole (R3.4 arc with its slit) in the cavity outline, listed in `loop_bores`
of `data/profiles.csv`, on the others it is a plain circle. Tapped bores (`tapped`, `pr.tap_bores`): 2, 3, 4, 4, 4, 4; the O4.2 corner holes are untapped (and
the 6060 has none).

| Size | Section area | Printed | Mass at 2.703 | Printed | Moments |
|---|---|---|---|---|---|
| 3060 | 591.30 (-0.12 %) | 592 | 1.598 | 1.6 | within 1 % |
| 3090 | 903.57 (+0.17 %) | 902 | 2.442 | 2.44 | within 1 % |
| 30120 | 1189.50 (+0.13 %) | 1188 | 3.215 (conflict) | 3.21 | within 1 % |
| 6060 | 969.81 (-0.12 %) | 971 | 2.621 (conflict) | 2.63 | within 1 % |
| 6090 | 1155.19 (+0.71 %, conflict) | 1147 | 3.122 (conflict) | 3.10 | within 1 % |
| 60120 | 1678.04 (+0.06 %) | 1677 | 4.536 (conflict) | 4.53 | within 1 % |

- **Slot-floor groove**: 0.3 deep at 120 degrees in every slot (2019 US p.2725, 2727, 2728 and 2729; 7010). The 2014 drawings show a flat floor.
- **60120 bosses**: the two bosses between the bores are 6 thick and 10 long from the inner side wall (2019 US p.2729; the 2014 drawing reads 5.88 and 10.33; 7013).
- **Declared conflicts** (`data/conflicts.csv`): the area of the 6090 (+0.71 %) with its mass, and the masses of the 30120 (0.0002 kg/m above the printed rounding),
  the 6060 (0.004 below) and the 60120 (0.0007 above) at the pooled 2.703. The 3090's area conflict is gone with the groove. No drawn value was back-solved: the cavity
  web that closes the 6090 (about 1.93) opens the 3060 and the 6060, so no one shared web fits every size (ruling E: the web is one value in `series-common.csv`, 2.0).
- **Density**: the S36 pages are the same 2014 edition and material as p.529 / p.530 and p.571, so they join that pool (A6N01SS-T5): fitted from the 2040, 3060, 3090, 30120,
  6060, 60120, 5050, 50100 and 606030 (the 3030, 6090 and 100100 are left out by their area conflicts, as the 2020 and 4040 are), range 2.7020 to 2.7041, used as 2.703.
  The rule: the midpoint of the range, rounded to the fewest decimals (2, then 3, then 4) that keep it inside the range (2.70 would be outside). No other group changes
  (their 2-decimal values are inside their ranges). The fit uses the printed areas and masses only, so a mass conflict is a section whose area differs from the printed one.
  A mass conflict holds at one material's density: `data/conflicts.csv` has a `material` column (blank = every material), so the 2040's holds for A6N01SS-T5 (2.703) and not
  for A6063SS-T5 (2.72). The band is half a unit of the printed digit taken from the printed text (3.10 is +-0.005, 3.1 is +-0.05).
- **Centered**: the 60120's central cavity is drawn 0.188 mm off the center line, 0.69 u with u = 0.272 mm (half the line plus the scale error), so it is modeled mirror-symmetric (sources.toml 7013); the centroid is 0.016 mm off. The 3060's O4.2 holes are at the printed 53.25 along;
  the 3090 / 30120 (83.2, 113.2) and the 6090 / 60120 (53.2 across, 83.2, 113.2 along) are printed too.
- **Refused as not modeled**, with the reason (sources.toml 7009):
  - **30300**: EFS6 only; modeled since 0.16.0 with the 2962 / 2970 table discrepancy declared.

## The 6 series 5050, 50100, 100100 and 606030 (2014 catalog p.2-579 and p.2-578, 0.14.0)

`HFS6-5050-500`, `HFSB6-50100-500`, `HFS6-100100-500` (p.579, HFS6 and HFSB6, `KHFS6` / `KHFSB6` in 4000 only) and `HFS6-606030-500` (p.578, HFS6 only, `KHFS6-606030-4000`).
Same slot, corner round, bore and tapping as the 3030 (series values of `data/series-common.csv`, RULING E); the chambers, notches and keyholes are read from the vector
outlines of the drawings and written in `data/shape.csv` (sources.toml 7018): recentred on the outer loop and symmetrized (D4 on the 5050, D2 on the 50100 and the 100100,
the diagonal mirror on the 606030; the largest deviation of any wall from its orbit is 0.20 mm, u = 0.30 mm). Printed beats drawn: Ø6.8 bores, the 606030's 5-Ø4.2 holes 23.2
apart, 5-R2 and the inside R0.3.

| size | our area | printed | our mass at 2.703 | printed | moments (ours / printed, smaller then larger) |
|---|---|---|---|---|---|
| 5050 | 859.18 (+0.25 %) | 857 | 2.322 | 2.32 | 216755 / 216000 (+0.35 %), the same |
| 50100 | 1611.88 (-0.13 %) | 1614 | 4.357 | 4.36 | 425339 / 424000 (+0.32 %), 1533099 / 1535000 (-0.12 %) |
| 100100 | 1813.13 (-11.25 %, conflict) | 2043 | 4.901 (conflict) | 5.52 | 2400490 and 2464051 / 2652000 (-9.5 %, -7.1 %, conflict) |
| 606030 | 866.33 (+0.27 %) | 864 | 2.342 (conflict) | 2.33 | 273245 / 273000 (+0.09 %), the same |

- **Slot-floor groove**: 0.3 deep at 120 degrees in every slot (2019 US p.2730 and p.2731; 7010). The 2014 drawings show a flat floor.
- **5050**: each O6.8 bore is a circle with three notches on its diagonals (the fourth side, towards the center, is the chamber's wall); the central chamber has R6 cores
  about the bores, walls 4 from the center and 45 degree arms at the series web from the slot flanks. The notch half width is the drawn 0.987: with the grooves the section
  meets the printed area without the back-solve to 1.051 that revision 1 has (sources.toml 7017). Each bore is tapped on its three arcs: 12 thread features per end.
- **50100**: three chambers; the eight O6.8 bores are keyholes in the upper and lower chamber outlines, the four outer ones tapped. The central chamber is the printed 18
  across (2019 US p.2731; 7018), 14 across its narrow part, its end walls 5 thick (both printed). Meets its printed area, mass and both moments with no back-solve.
- **100100**: one large chamber (its wall between the slots lies 43.25 from the center across the sides and 45, the printed 5 inside the face, across the top and bottom, so the drawn section is not square-symmetric, where
  the printed moments are equal). Area, mass and moments are declared source conflicts (`data/conflicts.csv`), nothing is tuned.
- **606030**: an L of three 30 x 30 cells (the upper-left quarter missing): six faces, eight slots, five R2 corners and the inside R0.3, two chambers, three O6.8 bores (three tapped
  holes per end) and five O4.2 holes. The wall at the end of each arm is the printed 2 (2019 US p.2730; 7018). With it and the grooves the printed area is met; the
  mass is a declared conflict (0.007 kg/m above the printed rounding).
- **Density**: 2.703 g/cm3, the pool above.
- **Still refused**: the types NFS6 / NFSB6 (all four sizes) and the 5050's HFSL6, HFSF6 and HFST6.
- No SolidCraft or proof build was run for these sizes in this change: the spec checks (`checks/`) are added with the first build check, so `PROVENANCE.md` stays at level none until then.

## 2. The design

`hfs-extrusion.recipe.json` is 208 SolidCraft commands, one per line:

1. **Parameters.** The section (`w`, `h`, `corner_r`, `tip_r`, `mouth`, `lip`, `cavity`, `d0`, `floor_half`, `depth`), each with
   a comment saying what it is and where it comes from; the code's values (`length`, `tap_l` ...); the wrench hole positions
   (`wh_h`, `wh_j`, `wh_k`, `wh_d`) and the hole positions derived from them.
2. **Profile2020.** One sketch on the YZ plane: the outline with four slots, every point an expression of the section
   parameters, `sketch.fillet` for the outer corners and the lip tips, and the center bore. Each slot floor carries the
   center V-groove of the printed 0.3 deep and 120 degrees (1.04 wide at the floor).
3. **Extrusion2020.** `solid.extrude` along +X by `length`.
4. **Taps.** A cosmetic M5 thread, depth 15, on the O4.2 pilot bore at each end (`TapL2020_1`, `TapR2020_1`).
5. **Wrench holes.** Twelve cylinder cuts, `Wrench<L|R><1-3><H|V>`, at the derived positions, diameter `wh_d`.
6. **Configuration.** One row, `2020`, holding the section values from `data/profiles.csv`. Rules switch the taps and wrench
   holes on from the parameters (`tap_l = 1` unsuppresses `TapL2020_1`; `wl_rows ≥ 2` with `wl_dir = 0` unsuppresses
   `WrenchL2H` ...), and keep `length` in 50 to 4000 mm, `K` lengths at 1000 or 4000 mm, and `wh_d` at 7.35 mm.

3b. **Profile2040 / Extrusion2040.** The two-slot profile is a second sketch in the same design: six slots, the central cavity as a
   second loop, two bores, built from `h2 = pitch + core + 2 * depth` so that it is valid at the parameter defaults (the sketches
   of every row are built, even suppressed ones). Taps `Tap<L|R>2040_<1|2>`, one per bore and end. The `2040` row sets
   `h = 40`, `pitch`, the cavity values and swaps which profile's features are suppressed.

3c. **Profile4040 / Extrusion4040.** The 40 x 40 profile is a third sketch in the same design, built from `s4 = pitch + core + 2 * depth` (the
   2040's trick again, so that it is valid at every row's values): eight slots, and one inner loop that is the central cavity *and* the
   four bores together. Each bore is a 300 degree arc (`sketch.arc.three_point`) open toward the center; the cavity is four chains of
   lines (arm, flank, wall, the two straight sides of a bore's opening) with `sketch.fillet` rounds, closed by the four arcs. Its
   points come from printed numbers (`cav_wall` 6 from the 6 / 8 / 12 / 8 / 6 chain, `cav_end` 18 from the printed lip 2, the flank
   from the printed web 1.5: `flank_c`) and from four measured ones (`arm_hw`, `notch_a`, `notch_r`, `arm_r`). Taps
   `Tap<L|R>4040_<1-4>`, one per bore and end, laid on the 300 degrees of wall that remain.

3d. **Profile2060 / Extrusion2060 and Profile2080 / Extrusion2080.** The 20 x 60 and 20 x 80 profiles are the 2040's structure with more
   bores: sketches built from `h3 = 2 * pitch + core + 2 * depth` and `h4 = 3 * pitch + core + 2 * depth` (60 and 80, the printed
   heights), slots on each long face level with the bores (3 and 4), one slot on each short face, and one closed central cavity
   between each pair of neighbouring bore cores (two and three), each the 2040's cavity shifted along the section. Taps
   `Tap<L|R>2060_<1-3>` and `Tap<L|R>2080_<1-4>`, one per bore and end. Every row sets `groove_w` to 1.0392 (the printed 0.3 deep
   at 120 degrees, 2019 US p.2686 for the three older rows).

3f. **Profile2525 / Extrusion2525 and Profile2550 / Extrusion2550.** The 25 x 25 and 25 x 50 profiles of the 2019 page: the 2020 and 2040
   slot outlines on the fixed square `s25` (= `c25` + two slot depths) and height `h25`, four corner hollows and, in place of the O4.2
   circles, one closed loop per O6.8 bore (four bore arcs, necks and four lobes); the 2550 adds the central cavity. The hollow and lobe
   coordinates are literal in the sketch (they come from `data/profiles.csv` through `src/profiles.py`, and the checker compares the
   built face with them); the slot values are the shared ones. Taps `Tap<L|R>2525_1_<1-4>` and `Tap<L|R>2550_<1-2>_<1-4>`: M8 depth 24, one thread feature on each of the four
   arcs of a bore (a thread takes one face).

3e. **Profile4060 / Extrusion4060 and Profile4080 / Extrusion4080.** The 40 x 60 and 40 x 80 profiles from the same page. The 4060 has
   two closed cavities (one each side of the printed 1.5 web, its ends chamfered) around four bore cores; the 4080 has an outer cavity at
   each end and a central cavity holding the four middle bores, which open into it. Each cavity wall sits a web `fweb` from the slot flank
   it follows; the other cavity values are the new parameters `mweb`, `core_r`, `cav_r`, `cham` and `leg`, and the derived `c60_*`, `c80_*`
   and `kh_*` lengths place the 45 degree flanks and the keyhole openings. Taps `Tap<L|R>4060_<1-4>` and `Tap<L|R>4080_<1-4>`.
   `fweb` is the series value 1.5 (printed on the 4040, drawn 1.500 on both pages), the same on both rows (RULING E, below).

Another profile is another sketch, another extrusion and another row in this same design. A profile with a different topology
would get a second design folder beside this one, with its own recipe and reader (`docs/designs.md`).

## Series-common dimensions (ruling E)

What the catalog marks "common to all series" (p.2686 Slot Bottom Details) and what is drawn identically across the profiles of a series
is defined once, in `data/series-common.csv`: one row per value, with its source and page, the profile fields it fills (`fills`: a field name,
or `field@key+key` where the same feature has different names on different profiles, as the 4040's `cross_web` and the 4060's `fweb`) and the
profiles it applies to (`applies`, empty = all). `data/profiles.csv` holds only what is the profile's own: its size, its slot and bore layout,
the printed table values and its own cavity features (the 4060's chamfer, the 4080's cavity round and leg). `src/common.py` merges the two; it
refuses a profile row that carries its own value for a shared column, `tools/tables` writes `tables/sections.csv` from the merged rows, and
`src/check.py` fails a code if two profiles of the series carry different values for a shared dimension. A back-solve may never move a shared
value for one profile alone: fit it jointly for every profile that shares it within the drawing's uncertainty, or back-solve a dimension that is
the profile's own, or declare a conflict; two profiles needing a shared value to move in opposite directions are evidence the error is not in it.

## 3. Sources and what is not guaranteed

Every number is a row in `data/*.csv` that cites a document (`S1` the 2020 drawing and table, `S2` tapping, `S3` wrench holes,
`S5` alterations, `S22` the 2014 product tables, `S31` the 2019 page 2688 for the 2060 and 2080, `S34` the 2014 page 2-571 for the 6 series 3030, `S32` the 2019 page 2686 / 2687 for the groove of the 2020, 2040 and 4040) and a page. `sources.toml` says, row by row, whether the number is **printed**
on the page, **measured** from the drawing at its own scale, or **derived**.

Not guaranteed (also listed in `generator.toml`):

- Two section values measured from the vector drawing rather than printed: where the slot cavity wall ends (`d0`) and the slot-floor
  half width (the same value), 2.94 mm to 0.01 mm on all seven drawings (2.939 on the 2020; rows 11, 2006, 3007, 4003, 5003). They are
  one series value (ruling E, below), never back-solved for one profile: the 2020 once was (2.90, ruling D, generator 0.7.0), which
  moved a value the other six profiles share. With 2.94 the 2020's area is 181.96 mm², 1.04 under the printed 183, a declared source
  conflict (below).
- The slot-floor center groove is printed (0.3 deep, 120 degrees, "Common to All Series" on the 2019 US catalog p.2686, S32;
  rows 1906, 2007, 3007), while the 2014 section drawings show it 0.3 × 0.6 (90 degrees).
- 2040: the central cavity between the two bore cores (walls at ±8, shoulders at ±2, R0.3 rounds), drawn but not dimensioned,
  measured from the drawing (row 2005); its roof and floor follow from the printed bore pitch 20 and core 8 (row 2004). The 2040
  drawing shows the lip tips sharp; the model rounds them with R0.3 as on the 2020 (0.12 mm at most).
- 2060 and 2080 (S31 p.2688): the shoulders (±2) and R0.3 rounds of the central cavities, the cavity wall end (`d0`) and the slot floor
  half width (2.94, as the 2040) are drawn, not dimensioned (rows 4003, 4004); the cavity walls at ±8 follow from the printed leg 2 and
  the cavity roof and floor from the printed bore pitch 20 and core 8. The slot-floor groove follows the page's printed 0.3 depth at 120 degrees (width 1.04), while the same
  page's section drawing shows it 0.3 deep and 0.6 wide (row 4005; the same for the other three profiles, rows 1906, 2007, 3007). End tapping (3 holes on the 2060, 4 on the 2080) comes from the 2014 tapping table
  (S2 p.757): the 2019 alteration pages (P.2862 on) are not published as PDFs (row 4010). The 2019 fixed-length table prints 4000 only;
  the generator also accepts 1000 for every profile (row 4011).
- 4060 and 4080 (S31 p.2688): the cavities are drawn, not dimensioned, apart from the printed 8 x 8 core, the 4060's 1.5 web and lip 2, and
  the 4080's leg 3.5: the arm width, rounds, chamfer and keyhole openings are measured (row 5004). The web between a slot flank and the
  cavity flank (printed 1.5 on the 4040, drawn 1.500 on both pages) and the web between two cavities (printed 1.5 on the 4060, drawn 1.500
  on the 4080) are series values, one each, not back-solved (rows 5005 to 5007; ruling E). At them the 4060 section is 659.87 mm² against
  the printed 665 (−0.77 %) and the 4080 997.79 against 994 (+0.38 %): opposite directions, so the error is not in the web. No dimension of
  their own reaches the printed areas within the drawings' uncertainty (±0.209 mm): both areas are declared source conflicts, with the
  4060's smaller moment (125460 against 126300) and the 4080's mass and both moments (data/conflicts.csv). End tapping (4 holes per end; the
  table does not say which four of the 4080's eight bores) comes from the 2014 table (row 5012).
- 2525 and 2550 (S31 p.2688): the four corner hollows, the lobes of each O6.8 bore and, on the 2550, the central cavity are drawn, not
  dimensioned: measured at 0.001 mm (rows 6003, 6004, 6006), one value for both profiles. The slot is the shared one (row 6002, 2.94).
  2525: area 303 against the printed 320, declared a source conflict with the mass and the moments (row 6005: the sweep of every drawn-only
  dimension against u = 0.225 mm, and the 16.6 mm² x 3.4² argument). 2550: the area is met by construction: the cavity's half width, drawn 11.2, is back-solved to 11.281 within u = 0.224 mm
  (row 6006; the shoulder height would move the wall 0.33 off). End tapping M8 depth 24 from the 2014 table (row 6008).
- 2020, 4060 and 4080: the printed area is declared a source conflict (above). No single systematic cause explains the gaps of the seven
  profiles (row 1908: the groove, the lip rounds, the outer corners, the bores and the slot depth each move all seven the same way, while the
  gaps have both signs).
- 2040, 4040, 2060, 2080, 4060, 4080, 2525 and 2550: wrench access holes (refused as not modeled).
- Wrench access hole depth (modeled through the whole section).
- The M5 end thread is cosmetic; its designation and depth are printed (row 1905).
- `FL` / `FR` on the 5 series (the catalog table lists the 6 and 8 series only).

The tapped hole is the printed pilot bore, O4.2 (the ISO tap drill of M5), never the nominal thread diameter, the same
convention as SolidCraft's own tapped hole.

## 4. The checker

`src/ext.py` reads the code into what the part must be, from `data/` only; it shares nothing with the reader or the design.
`src/check.py` measures the part SolidCraft inserted: the bounding box; slot mouth, cavity, lip, depth and core; the groove's
two flank planes (45 degrees on the 2014 profiles, the printed 120 degrees included on the 2060 and 2080), depth and width; the bores, the corner and lip-tip rounds; each thread's designation, depth and pilot
diameter; each wrench hole's diameter and position (for a crisscross `P` code, the horizontal and the vertical holes each on their own); on the 2040, 2060 and 2080 also the core, the leg, the cavity's width, height and wall length and the
depth of every slot; and the section area, mass per meter and moments against the printed
table (area within 0.3 %, moments within 1 %, mass within half a unit of the printed digit). SolidCraft's own inertia tensor of a plain
bar is compared with the printed moments up to 1000 mm only: for longer bars it drifts (on 0.57.0, 2040: -0.6 % at 1000 mm, -2.1 % at
4000 mm). `tools/check` runs it on every
code in `codes.txt` and checks that every `!CODE` is refused by both SolidCraft and the checker.

## Proof

`tools/proof HFS5-2020-500 --public` compares the inserted part with the catalog drawing on p.529. The full proof, with every
dimension row, the spec check and our own pictures, is [PROOF-HFS5-2020-500.md](PROOF-HFS5-2020-500.md); it holds no vendor imagery. The page with MISUMI's
drawing, the overlay and the zoom stays local: `tools/proof HFS5-2020-500` regenerates it as `.proof/HFS5-2020-500/proof.pdf`
from the public catalog. The summary below is what it found.

| Check | Catalog | This part | Difference | Band |
|---|---|---|---|---|
| Outline against the p.529 drawing (both ways) | drawn, line 0.30 mm | max 0.110 mm to ours, 0.100 mm back | | half the line width (0.15 mm) |
| Sectional area, mm² | 183 (printed) | 181.96 (exact integral of the inserted end face; **declared source conflict**, see below) | −0.57 % | 0.3 % (3 printed figures) |
| Mass, kg/m (area × 2.703 g/cm³, A6N01SS-T5, not independent) | 0.5 | 0.492 | | half a unit of the printed digit |
| Ix = Iy, mm⁴ | 7420 | 7419 | −0.02 % | 1 % |
| Ix + Iy from SolidCraft's own inertia tensor, mm⁴ | 14840 | 14772 | −0.46 % | 1 % |

The row above is made only for bars up to 1000 mm: SolidCraft's inertia tensor of a longer bar drifts from the section's
polar moment (2020 on 0.57.0: −1.4 % at 1500 mm, −3.3 % at 4000 mm). The band stays 1 %; Ix and Iy from the exact section
are checked at every length.
| Slot mouth, cavity, lip, depth, core, bore, corner radius | printed | equal | 0.000 | 0.005 mm |
| Groove depth and the 120 degree groove | printed (2019 p.2686) | equal | 0.02 mm | |
| Cavity wall end and floor half width (one value) | drawn, not printed: reads 2.939 | 2.94, the one series value shared by all seven profiles (ruling E) | +0.001 mm | ±0.15 mm (half the line width) |

The 2014 drawing's groove is 0.3 × 0.6 (90 degrees); the 2019 US catalog p.2686 prints 0.3 and 120 degrees for every series, which takes
0.62 mm² out of the section over the four slots. With it and the series slot floor (half width 2.94, one value for all seven profiles, `data/series-common.csv`)
the section is 181.96 mm², 1.04 below the printed 183 and outside the 0.3 % band (lower edge 182.45). Ruling (E): the floor is shared with the
2040 to 4080, whose areas pull it the other way, so no joint value closes the 2020 (it would need 2.920 or less; the 2060 and 2080 need 2.932 or
more); the area is therefore a declared source conflict (`data/conflicts.csv`, shown as CONFLICT, never counted as a match). Ix = Iy and the
mass stay in band. The catalog prints no section modulus and no density. Density is set per stated material (`data/materials.csv`,
`src/profiles.py density`): a printed value first; else one back-solved from that material's own printed mass and printed area
(A6063SS-T5: 2.72 g/cm³ from the 2040 row alone, the 4040 left out; A6N01SS-T5: 2.703 g/cm³ pooled from the 2040, 3060, 3090, 30120, 6060, 60120, 5050, 50100 and 606030 rows, range 2.702 to 2.704, the 2020, 4040, 3030, 6090 and 100100 left out, see their conflicts; A6N01SS-T5 or 6005A-T5, the 2060, 2080, 4060 and 4080 of the 2019 page: 2.71 g/cm³ from their own four rows, range 2.704 to 2.711, never pooled with the 2014 rows); else, when the printed
figures are too coarse (A6063S-T5: the 2020's one-decimal mass allows 2.46 to 3.01), the alloy's published nominal value (2.70 g/cm³,
Hydro's EN AW-6063 data sheet, S30). Never another alloy's value. The mass row is therefore a check of our area against the printed
area, not independent evidence. `tools/check` passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### HFS5-2040-500 (p.530)

`tools/proof HFS5-2040-500` against the p.530 drawing (`.proof/HFS5-2040-500/proof.pdf`, local only):

| Check | Catalog | This part | Difference | Band |
|---|---|---|---|---|
| Outline against the p.530 drawing (both ways) | drawn, line 0.35 mm | max 0.125 mm to ours, 0.100 mm back, 95 % within 0.072 mm | | half the line width (0.176 mm) |
| Sectional area, mm² | 324 (printed) | 323.48 (exact integral of the inserted end face; 0.02 below the printed rounding) | −0.16 % | 0.3 % |
| Mass, kg/m (area × 2.703 g/cm³, A6N01SS-T5, not independent) | 0.88 | 0.8744: CONFLICT, declared | -0.60 % | half a unit of the printed digit (0.005) |
| lx, mm⁴ (smaller) | 13580 | 13561 | −0.14 % | 1 % |
| ly, mm⁴ (larger) | 51300 | 51179 | −0.24 % | 1 % |
| Ix + Iy from SolidCraft's own inertia tensor, mm⁴ | 64880 | 64551 | −0.51 % | 1 % |
| Slot mouth, cavity, lip, depth, core 8, bore, bore pitch 20, corner radius | printed | equal | ≤ 0.001 mm | 0.005 mm |
| Cavity width and wall length, d0, floor half width | drawn, not printed | equal to the drawing's reading | ≤ 0.002 mm | (not independent) |
| Groove depth and the 120 degree groove | printed (2019 p.2686) | equal | 0.02 mm | |

The 0.125 mm is the lip tips: this drawing shows them sharp, the model rounds them with R0.3 (see not guaranteed). `tools/check`
passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### HFS5-2060-500 and HFS5-2080-500 (2019 catalog p.2688)

`tools/proof HFS5-2060-500 --public` and `tools/proof HFS5-2080-500 --public` against the 2019 page's drawings
([PROOF-HFS5-2060-500.md](PROOF-HFS5-2060-500.md), [PROOF-HFS5-2080-500.md](PROOF-HFS5-2080-500.md); the pages with the drawing stay local):

| Check | 2060 | 2080 | Band |
|---|---|---|---|
| Outline against the drawing (both ways) | max 0.110 / 0.100 mm, line 0.44 mm | max 0.111 / 0.101 mm, line 0.43 mm | half the line width |
| Sectional area, mm² (printed 464 / 605) | 464.99 (+0.21 %) | 606.50 (+0.25 %) | 0.3 % |
| Mass, kg/m (area × 2.71 g/cm³, not independent) | 1.260 (printed 1.26) | 1.644 (printed 1.64) | half a unit of the printed digit |
| Smaller moment, mm⁴ (printed 19700 / 25600) | 19703 (+0.02 %) | 25845 (+0.96 %) | 1 % |
| Larger moment, mm⁴ (printed 159800 / 360000) | 159635 (-0.10 %) | 361089 (+0.30 %) | 1 % |
| Ix + Iy from SolidCraft's inertia tensor, mm⁴ | -0.31 % | +0.17 % | 1 % |
| Slot, lip, core, leg, bore, bore pitch, corner radius, groove depth and the 120 degree groove | printed | equal | 0.005 mm (0.02 mm groove) |

The 2080's smaller moment is near the band edge; the proof's note 9 and `sources.toml` row 4007 show why no conflict is declared. The
section drawing draws the groove 0.6 wide (90 degrees) while the Slot Bottom Details print 120 degrees; the printed value is used.
The 2019 end-tapping alteration pages are not published, so the tapping table of the 2014 catalog (S2) is used. `tools/check`
passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### HFS5-2525-500 and HFS5-2550-500 (2019 catalog p.2688)

`tools/proof HFS5-2525-500 --public` and `tools/proof HFS5-2550-500 --public` against the 2019 page's drawings
([PROOF-HFS5-2525-500.md](PROOF-HFS5-2525-500.md), [PROOF-HFS5-2550-500.md](PROOF-HFS5-2550-500.md); the pages with the drawing stay local):

| Check | 2525 | 2550 | Band |
|---|---|---|---|
| Outline against the drawing (both ways) | max 0.188 / 0.190 mm, line 0.45 mm | max 0.207 / 0.207 mm, line 0.45 mm | half the line width |
| Sectional area, mm² (printed 320 / 503) | 302.86 (-5.35 %): CONFLICT, declared | 502.995 (0.00 %, cavity half width back-solved) | 0.3 % |
| Mass, kg/m (area × 2.71 g/cm³, not independent) | 0.8208 (printed 0.81): CONFLICT, declared | 1.363 (printed 1.36) | half a unit of the printed digit |
| Moments, mm⁴ (printed 17100 / 29700 and 127400) | 17179 each (+0.46 %): CONFLICT, declared | 29531 (-0.57 %), 127948 (+0.43 %) | 1 % |
| Ix + Iy from SolidCraft's inertia tensor, mm⁴ | +0.11 % | +0.12 % | 1 % |
| Slot, lip, core 13, O6.8 bore, bore pitch, corner radius, groove depth and the 120 degree groove | printed | equal | 0.005 mm (0.02 mm groove) |

The 2525's printed area, mass and moments contradict each other and the printed dimensions: reaching 320 mm² would raise Ix + Iy past
what the printed moments allow, and no drawn-only dimension closes it within the drawing's uncertainty (`data/conflicts.csv`, rows 6005
to 6007). The 2550's drawn section is 0.334 % above the printed area; its one value drawn on this profile alone, the central cavity's
half width, is back-solved from 11.2 to 11.281 (+0.081, inside u = 0.224 mm; ruling D), so the proof row of the cavity width reads
0.162 off and is listed as such. The shoulder height was not used (+0.164 moves the wall 0.33 off; +0.017 only reaches the band edge).
Its moments are inside the 1 % band, beyond the printed rounding. The corner hollows, lobes and slot are shared values
(`data/series-common.csv`). `tools/check` passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### The other shapes (2019 catalog p.2689): HFS30A5-20, HFS45A5-20, HFS60A5-20, HFS5-404020, HFSR5-404020, HFSR5-2020

`tools/proof <code> --public` for each, against the page's six drawings ([PROOF-HFS30A5-20-500.md](PROOF-HFS30A5-20-500.md),
[PROOF-HFS45A5-20-500.md](PROOF-HFS45A5-20-500.md), [PROOF-HFS60A5-20-500.md](PROOF-HFS60A5-20-500.md), [PROOF-HFS5-404020-500.md](PROOF-HFS5-404020-500.md),
[PROOF-HFSR5-404020-500.md](PROOF-HFSR5-404020-500.md), [PROOF-HFSR5-2020-500.md](PROOF-HFSR5-2020-500.md); the pages with the drawing stay local):

| Check | 30A | 45A | 60A | 404020 | R404020 | R2020 |
|---|---|---|---|---|---|---|
| Outline against the drawing, max both ways (line 0.33 mm) | 0.785 mm (printed beats drawn, below) | 0.628 / 0.589 mm (same) | 0.111 / 0.100 mm | 0.111 / 0.100 mm | 0.005 mm | 0.110 / 0.100 mm |
| Area, mm2 (printed) | 227.50 (228) | 220.78 (221) | 227.38 (227) | 433.94 (429): CONFLICT, declared | 419.28 (419) | 149.45 (153): CONFLICT, declared |
| Ix / Iy, mm4 (printed) | 8002 / 9842 (8000 / 9800) | 8590 / 9466 (8200 / 9200): CONFLICT, declared | 8664 / 9258 (8600 / 9200) | 65936 (66100) | 59595 (59500) | 5524 (5700): CONFLICT, declared |
| Ix + Iy from SolidCraft's inertia tensor, mm4 (printed sum) | 17781 (17800) | 17990 (17400): CONFLICT, declared | 17868 (17800) | 131643 (132200) | 118897 (119000) | 10999 (11400): CONFLICT, declared |
| Mass, kg/m at 2.69 g/cm3 (printed) | 0.612 (0.61) | 0.594 (0.59) | 0.612 (0.61) | 1.167 (1.16): CONFLICT, declared | 1.128 (1.13) | 0.402 (0.42): CONFLICT, declared |
| Slot, lip, bore, corner round, groove depth and 120 degree groove, overall size where printed | printed | equal | equal | equal | equal | equal |

The 30A and 45A outlines differ from the drawing by up to 0.785 and 0.628 mm: the printed base-to-bore height 10 and the printed
30 degrees (the 30A drawing shows 25.4) are followed where the drawing differs by about 0.5 mm (sources.toml row 6102), and the 45A left wall (8.0, drawn
8.113) and the 30A cap (8.023, drawn 8.187) are back-solved from the printed area within u = 0.165 mm (ruling D), so those rows stay beyond the line width, with their notes. Every
declared conflict is in `data/conflicts.csv`; the SolidCraft inertia-tensor row follows the section moments' conflict. The other shapes read the shared slot,
groove, bore, tapping and web values from `data/series-common.csv` (ruling E); the density of this page's figures is its own group, `A6N01SS-T5 [S33]`
(2.69 g/cm3, fitted from the 60A, 45A, 30A and R404020; the 404020 and R2020 are left out by their area conflicts). `tools/check` passes every code in `codes.txt`
on SolidCraft 0.55.0 and 0.57.0.

### The 6 series 3030 (2014 catalog p.2-571): HFS6-3030

The checker's numbers for `HFS6-3030-500` (the SolidCraft rows are added with its proof after the first build check): section area 331.72 mm2 (printed 333, a declared conflict), Ix = Iy
28400 mm4 (printed 2.83 x 10^4), mass 0.897 kg/m at 2.703 g/cm3 (printed 0.9); the density is the pooled
2014 A6N01SS-T5 group.

### The 6 series 3060, 3090, 30120, 6060, 6090 and 60120 (2014 catalog p.2-573 to p.2-577)

Section areas, moments and masses are in the table of their section above. The proof sheets (`tools/proof HFS6-3090-500` and the others) overlay the model's section on
the page's own drawing (stroke 0.567 pt, scale from the printed section size, clips in `DRAWINGS` of `src/proof.py`), print one row per printed dimension, and
carry the declared conflicts. No SolidCraft or proof build was run for these sizes in this change: the checker's SolidCraft rows and the spec checks are added
with the first build check, so `PROVENANCE.md` stays at level none until they exist.

## Run

```
tools/model vendors/misumi/hfs/extrusion        # build hfs-extrusion.sc from the recipe
tools/gen HFS5-2020-120-LTP-RTP-LCH             # -> out/<code>.sc, inserted through SolidCraft (--step for STEP)
tools/check vendors/misumi/hfs/extrusion        # every code in codes.txt; writes checks/<SolidCraft version>/
tools/proof HFS5-2020-500                       # the proof page, in .proof/ (local only)
tools/tables vendors/misumi/hfs/extrusion       # rewrite tables/ after a change to data/
tools/provenance vendors/misumi/hfs/extrusion   # rewrite PROVENANCE.md (never edit it by hand)
```

SolidCraft 0.55.0 or newer. `PROVENANCE.md` (generated) lists where every number comes from and how it was checked.

## The 8 series standard sections (2014 p.2-631 to p.2-637)

HFS8 now models 4040, 4080, 8080, 40160, 80160 and the L-shaped 808040, with slot width 10 mm. Configurable lengths are 50–4000 mm in 0.5 mm steps. Fixed K lengths are 4000 mm; KHFS8-4040 and KHFS8-4080 also allow 1000 mm. HFSB8 is sold for 4040, 4080, 8080 and 80160; CAF8 for 4040, 4080 and 8080; HFSY8 for 4040 only. The 40120 table lists EFS/NEFS, so no HFS8-40120 is accepted. Internal profile keys prefix the printed size with 8 to distinguish 5 series 4040 and 4080.

The envelope, mouth, lip, core, pitch, bore diameters, outer rounds and corner-hollow sizes follow printed labels. Slot-floor half width, lip-tip rounds, groove, chamber walls, bore reliefs and inner rounds are measured from the PDF paths. Each shared value belongs in series-common.csv. No dimension is back-solved. Area and moment gaps against the printed tables are declared in conflicts.csv, with the shared-value sweep behind each in `CONFLICT_SWEEP` (src/proof.py).

| Refused section or alteration | Reason |
|---|---|
| NEFS8, NFS8, EFS8 and black variants | Different chamber and bore details |
| NFSL8, HFSL8, HFSLB8 | Light sections |
| GFS8 and high rigidity variants | Different walls and material |
| HFSF8, HFST8, HFSH8, HFSC8 and corresponding EFS/GFS/black variants | Flat faces or heavy section |
| HFSP8, HFSHP8, GFSP8 | Milled faces |
| HFS30A8, HFS45A8, HFS60A8, HFS45TR8, HFSR8 | Angled or arched outlines |
| HFSMG8, HFSFMG8, HFSMGQ8 | Bent sections |
| HFS8-6T, HFS8-6H, HFS8-5Y | Mixed slot widths; outside the straight standard grammar |
| Wrench holes and heli-coil tapping | Not modeled |

End tapping follows p.2-757: M12 depth 36 on 4040 (one), 4080 (two), 40160 (four), 808040 (three); M8 depth 24 on 8080 and 80160 (four per end, the outer four only on 80160). A6N01SS-T5 density is pooled with the existing 2014 material group; new rows with area conflicts are excluded, never used to choose a density that makes a model pass. The rework replaces traced PDF pieces with symmetric tangent chambers and equal bore reliefs. `src/recipe8.py` regenerates their sketches and thread picks from the exact section loops without coordinate rounding. Offline tests reconstruct the committed sketches and compare integrated area to 0.001 mm2, require named radii and continuous loops, and recognize each lobed bore's four partial walls. Catalog outline distances are 0.024, 0.139, 0.010, 0.025, 0.006 and 0.271 mm respectively, below each drawing's half stroke. Shared-value sweeps and required shifts are recorded with the conflict declarations. SolidCraft builds all six sizes with every spec row passing (volume, bores, end tapping and inertia); the only non-passing rows are the declared conflicts.


EFS6 (0.17.0): only EFS6-30300 remains, sourced from MISUMI 2019 US p.2728
(S41). The newest US catalog governs a family's sizes and printed figures;
older or other-region pages supply drawings only when the US page lacks them.
EFS6 and EFSB6 in 3030, 3060, 3090, 30120 and 606030, including K codes,
are refused as "not sold on MISUMI US (2019 US catalog)" (S38-S42,
p.2722-2731). Configurable 30300 lengths are 50-4000 mm by 0.5 mm.
KEFS6 is named in the type table; the fixed-length heading gives 4000 mm,
although its product rows list KHFS6 only. No other K length is inferred.

The same rule covers NFS5 and NFSB5 (0.18.0): the 2019 US catalog, p.2686 and p.2687 (S32), does not list them in 2020, 2040 or
4040, so they and their K codes are refused, and the message names the HFS5 or HFSB5 with the same section. Parts already in a design
keep working (`tools/rebuild-check` in CI). HFSY6-3060 comes only as KHFSY6-3060-4000 (p.2725).

The US vector section agrees with 2014 p.576 within line width, so geometry
is retained and the proof now uses the US drawing. Printed area 2962 mm2
(older fixed table 2970), mass 7.15 kg/m (2014: 8.15) and larger moment
2126000 mm4 remain declared conflicts. The mass check uses the US 7.15.
The pooled A6N01SS-T5 density is 2.703 g/cm3;
no model area enters that calculation. Fresh SolidCraft checks and public
proofs are required for this version; older check records are historical.

Crisscross wrench holes (0.19.0): `LCP` / `LWP` / `LEP` and `RCP` / `RWP` / `REP` were refused because the p.759 text names them
"crisscross" without saying how. The drawings on the same page settle it: each shows a hole in a horizontal and a hole in a
vertical slot at every H / J / K position, so `P` drills both directions at the same positions. Only codes that were refused
now build; the `H` and `V` codes keep their model and their check rows.

Code reading (0.19.1): no printed ordering code changes. The hyphens are required, as printed (SolidCraft read `HFS52020-800` as
`HFS5-2020-800`, which the checker refused). A code that lacks one hyphen is refused with the code it stands for, or with both when it
can stand for two (`HFS5-40402050: did you mean HFS5-4040-2050 or HFS5-404020-50?`). The part number writes the length one way (`800`, not `800.0` or `0800`). The 45 degree
cuts `LAT45` to `RDT45` (2014 p.2-757) are refused as valid but not modeled instead of as unknown. Wrench access holes on the
`HFS30A5-20`, `HFS45A5-20`, `HFS60A5-20`, `HFSR5-2020` and `HFSR5-404020` are refused as not offered: the table on 2014 p.2-759 prints a dash for them.
On p.2-760 the vertical (`V`) and crisscross (`P`) codes are dashed for `HFS6-50100`, `EFS6-30300`, `HFS8-80160` and `HFSB8-80160` (the last keeps
`RCP`, `RWP` and `REP`, whose cells are open), and are refused as not offered.
Every refusal has the same words from SolidCraft and the checker.

Catalog re-read (0.19.2): no part changes. The sizes that are not sold in the US cite the pages that show it (2019 US p.2723, 2725, 2728
and 2730). The web between a slot flank and the cavity flank and the R0.3 lip tips are measured, not printed: the 1.5 printed on the 4040
is the rib between two neighboring slots, and the printed R0.3 is the inside corner of the L sections. The 8 series side walls (3, 2.5
and 5) and the web 2 of the 3090 and 6090 are printed.

Checker (0.20.4): a side hole nobody asked for, a wrench hole off the center line or through one wall only, a thread that is not on a tapped bore
and a thread on an end that was not ordered now fail. No shape and no accepted code changed; the dashed wrench codes above say "not offered".

Shape corrections (0.20.0): new 6 series parts have the slot-floor groove the 2019 US pages print and the printed inner walls of the 60120, 50100, 606030 and
30300 (revision 2 below). `HFSR5-2020` takes end tapping: M4 depth 12 in its O3.3 bore (2014 p.2-757). The wrench hole table's 25 mm row is 12.5 / 25 / 25
(2014 p.2-759); those holes are not offered, so no part changes.

Checker (0.20.1): every wall, chamber, core and web the catalog prints a number for has its own row in the spec check, measured between the two faces its
dimension ends at (`PRINTED_WALLS` in `src/check.py`). No part changes.

Labels (0.20.3): 91 boundary elements of `data/shape.csv` that stand at a printed number were called measured and are cited as printed now: walls,
the 12 / 18 chains, the 12 bore cores, the web 2 beside a slot flank of the 3090 and 6090, and the bore arcs (half the printed Ø6.8 or Ø3.3). No value and no part changes.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the newest shape
(`docs/designs.md`, "Shape revisions"). `hfs-other-shapes`:

- 1: as first released.
- 2 (0.20.0): slot-floor groove 0.3 mm deep on every 6 series size (the 30300 with the EFS form, one groove more either side); 60120 bosses 6 thick and 10 long;
  50100 central chamber 18 across; 606030 end walls 2; 5050 bore notches as drawn (0.987 half width, was 1.051); 30300 chamber walls 12.4 and 9.0 from the center (0.001 mm).

Revision 2 of the 5050 has its own sketch and extrusion with plain numbers (`Profile5050R2`), under the body name `Extrusion5050`; revision 1 keeps the released
sketch. Points written as a choice between two numbers changed the body of a saved part, and SolidCraft 0.55.0 and 0.57.0 refused the 4000 mm bar.

`hfs-extrusion` has no correction and no revision.
