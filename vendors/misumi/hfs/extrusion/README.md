# misumi.hfs.extrusion: MISUMI aluminium extrusions, 5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080 and the other shapes of p.2689

Type the ordering code, get the part: `HFS5-2020-497.5-TPW-LEV-REH` inserts a 497.5 mm MISUMI 5 series 2020 extrusion, tapped
at both ends, with three vertical wrench access holes at the left end and three horizontal ones at the right, as a native,
parametric SolidCraft design. `HFS5-2040-1000-LTP-RTP` inserts the two-slot 2040 profile, tapped at both ends (two M5 holes per
end), `HFS5-4040-500-TPW` the 40 x 40 profile with two slots on each side and four bores (four M5 holes per end), and
`HFS5-2060-500` / `HFS5-2080-500` the 20 x 60 and 20 x 80 profiles (three and four slots on each long face, three and four bores), and `HFS5-4060-500` / `HFS5-4080-500` the 40 x 60 and 40 x 80 profiles (two cavities and four bores; three cavities and eight bores).
Every number comes from the MISUMI FA catalogue (2014, pages 2-529 and 2-530 and the alteration pages 2-755 to 2-760; for the
2060, 2080, 4060 and 4080, the 2019 US edition, page 2688) and is cited in `sources.toml`.

This generator models the **2020, 2040, 4040, 2060, 2080, 4060 and 4080 profiles**. The 6 series is refused as not modelled. On the 2040, 4040,
2060, 2080, 4060 and 4080, wrench access holes are valid alterations that are refused as not modelled (the catalogue shows where they go on a one-slot section
only), and `HFSY5` is refused because p.530 does not list it. The 2060, 2080, 4060 and 4080 are sold as `HFS5` and `KHFS5` only (page 2688
lists no other type for them: `HFSB5`, `NFS5` and `CAF5` are refused as not sold). **The 4040 carries a declared source conflict:** MISUMI's printed area (472 mm²) cannot be reached
with its printed dimensions and printed moments at once. The part follows the dimensions and moments. The area and mass rows show as
`CONFLICT`, are never counted as passes, and fail if the conflict ever stops being real (`data/conflicts.csv`, the 4040 proof).

The generator has four pieces. Read them in this order.

| Piece | Where | What it does |
|---|---|---|
| 1. Code reader | `parametric/hfs-extrusion/generator.toml`, `generator.rhai`, `tables/` | SolidCraft runs it: an ordering code becomes a configuration row and parameter values, or a refusal that says why |
| 2. Design | `parametric/hfs-extrusion/hfs-extrusion.recipe.json` | the SolidCraft commands that make the parametric model (`tools/model` builds `hfs-extrusion.sc` from it) |
| 3. Sources | `data/*.csv`, `sources.toml` | every number, with its page and how it was read |
| 4. Checker | `src/` | reads the code and the catalogue tables on its own and measures the part SolidCraft inserted |

## 1. The ordering code and its reader

```
[K]<type>5-<2020|2040|4040|2060|2080|4060|4080>[-<length>][-<alteration>]...
```

| Field | Allowed values | Source |
|---|---|---|
| `K` prefix | fixed length: 1000 or 4000 mm, no alterations | S1 p.529 |
| type | `NFS5` `NFSB5` `HFS5` `HFSB5` `CAF5` `HFSY5` (2020 only: p.530 lists no `HFSY5`; 2060, 2080, 4060 and 4080: `HFS5` only, p.2688): material and finish only, the section is the same. Other 5 series types of the catalogue (`NFSF5`, `HFST5`, `HFSR5` ...) are different sections and are refused as not modelled | S1 p.529 |
| length | 50 to 4000 mm in 0.5 mm steps; tolerance ±0.5, or ±0.2 with `SC` (L ≤ 1500) | S1 p.529, S5 |
| `LTP` / `RTP` / `TPW` | end tapping, left / right / both ends: M5, depth 15, in each bore (one on the 2020, two on the 2040, four on the 4040, three on the 2060, four on the 2080, four on the 4060, four on the 4080) | S2 p.757 |
| `<L\|R><C\|W\|E><H\|V>` | wrench access holes at the left or right end: one, two or three holes, horizontal or vertical. First hole 10 mm from the end, then 20, then 20; diameter 7.35 | S3 p.759 |
| `FL` / `FR` | moves that end's wrench holes 3 mm toward the end (the table lists the 6 and 8 series only, so this is unverified on the 5 series and says so) | S3 p.760 |
| `SC` | high precision cut: tolerance only, no geometry | S5, S2 |
| refused, with a message | `LHP` / `RHP` / `HPW` heli-coil tapping, `CW` chamfer, `P` (crisscross) wrench holes, 45 degree cuts and the other S5 alterations; wrench codes on the 2040, 4040, 2060 and 2080; the 6 series | S2, S3, S5 |

`generator.toml` holds the code template, `[K:fixed]{part_type}-{profile}[-{length}][-{alts}]`. `generator.rhai`
(`resolve`) checks the fields against `tables/` and returns the configuration row (`2020`) and the parameter values: `length`,
`tap_l`, `tap_r`, `wl_rows` / `wl_dir` / `wl_shift` and the same for the right end, and the wrench hole diameter. It also
writes the part number and the description, which names the source page, links MISUMI's product page and says which values
are measured from the drawing. `tables/` is written from `data/` by `tools/tables`, never by hand.

## The other shapes (2019 US catalogue p.2689): a second design

`HFS30A5-20-500`, `HFS45A5-20-500` and `HFS60A5-20-500` (two slot faces at 30, 45 and 60 degrees, `HFS__A5` with the angle filling the
blanks), `HFS5-404020-500` (an L of two 20 wide legs closed by a diagonal web), `HFSR5-404020-500` (the same with an R20 arc and two
cavities) and `HFSR5-2020-500` (a 20 x 20 with an R15 arc and one cavity, an O3.3 bore) are the six shapes of page 2689. Their sections
are not slot-cell profiles, so they are the generator's second design, `parametric/hfs-other-shapes/` (its own template
`[K:fixed]{part_type}-{size}[-{length}][-{alts}]`, reader, tables and recipe; for one code exactly one design accepts it). The profile
keys are `30A20`, `45A20`, `60A20`, `404020`, `R404020` and `R2020` (the type's own marks and the size).

- **Where the numbers are.** `data/shape.csv` is a table of boundary elements (lines by normal angle and distance from the bore axis or
  the centre of the square, circle arcs, and lines parallel to a slot flank at the shared 1.5 web), each row with its status (printed,
  measured, back-solved) and a note; `src/free.py` joins them (rounding each junction) into closed loops. The slot is the shared one
  (mouth 6, lip 2, cavity 12, depth 6, groove 0.3 at 120 degrees, R0.3). The recipe's sketches are written from those loops.
- **Printed beats drawn.** The 30A and 45A drawings sit about 0.5 mm off their printed base-to-bore height 10, and the 30A shows 25.4
  degrees where 30 is printed: the printed numbers are followed (sources.toml 6002). The 45A slot face keeps its drawn distance.
- **Back-solved (ruling D).** The 45A left wall's inner face (8.0, drawn 8.113) and the 30A cap's inner face (8.023, drawn 8.187)
  are fitted to the printed area within the drawing uncertainty (0.165 mm).
- **Declared source conflicts** (`data/conflicts.csv`, shown as `CONFLICT`): the 404020's printed area 429 and mass 1.16; the 45A's
  printed Ix and Iy; the R2020's printed area 153, mass 0.42 and moments. For each, the tool in the row shows what moving every
  drawn-only dimension within the uncertainty can and cannot reach.
- **Not modelled.** Wrench access holes (refused); end tapping on the R2020 (refused: its O3.3 bore is ringed on the page, but the tap size
  is on the alteration pages, which are not available); `KHFSR5-404020` (the fixed length table has no such row). End tapping on the
  others is M5 depth 15 on the ringed bores, from the 2014 table (S2), like the 2060 and above. Only `HFS5`, `HFSR5` and `HFS__A5`
  are sold (A6N01SS-T5, clear anodize, one merged cell on the page); the density of this page's figures is its own group (data/materials.csv).

## 2. The design

`hfs-extrusion.recipe.json` is 208 SolidCraft commands, one per line:

1. **Parameters.** The section (`w`, `h`, `corner_r`, `tip_r`, `mouth`, `lip`, `cavity`, `d0`, `floor_half`, `depth`), each with
   a comment saying what it is and where it comes from; the code's values (`length`, `tap_l` ...); the wrench hole positions
   (`wh_h`, `wh_j`, `wh_k`, `wh_d`) and the hole positions derived from them.
2. **Profile2020.** One sketch on the YZ plane: the outline with four slots, every point an expression of the section
   parameters, `sketch.fillet` for the outer corners and the lip tips, and the centre bore. Each slot floor carries the
   centre V-groove of the printed 0.3 deep and 120 degrees (1.04 wide at the floor).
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
   four bores together. Each bore is a 300 degree arc (`sketch.arc.three_point`) open toward the centre; the cavity is four chains of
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

3e. **Profile4060 / Extrusion4060 and Profile4080 / Extrusion4080.** The 40 x 60 and 40 x 80 profiles from the same page. The 4060 has
   two closed cavities (one each side of the printed 1.5 web, its ends chamfered) around four bore cores; the 4080 has an outer cavity at
   each end and a central cavity holding the four middle bores, which open into it. Each cavity wall sits a web `fweb` from the slot flank
   it follows; the other cavity values are the new parameters `mweb`, `core_r`, `cav_r`, `cham` and `leg`, and the derived `c60_*`, `c80_*`
   and `kh_*` lengths place the 45 degree flanks and the keyhole openings. Taps `Tap<L|R>4060_<1-4>` and `Tap<L|R>4080_<1-4>`.
   `fweb` is drawn 1.500 on both pages but is back-solved from each page's printed sectional area, within the drawing's uncertainty
   (rows 5005 to 5007), so each row sets its own value.

Another profile is another sketch, another extrusion and another row in this same design. A profile with a different topology
would get a second design folder beside this one, with its own recipe and reader (`docs/designs.md`).

## 3. Sources and what is not guaranteed

Every number is a row in `data/*.csv` that cites a document (`S1` the 2020 drawing and table, `S2` tapping, `S3` wrench holes,
`S5` alterations, `S22` the 2014 product tables, `S31` the 2019 page 2688 for the 2060 and 2080, `S32` the 2019 page 2686 / 2687 for the groove of the 2020, 2040 and 4040) and a page. `sources.toml` says, row by row, whether the number is **printed**
on the page, **measured** from the drawing at its own scale, or **derived**.

Not guaranteed (also listed in `generator.toml`):

- Two section values measured from the vector drawing rather than printed: where the slot cavity wall ends (`d0` 2.94 on the 2040 and
  4040) and the slot-floor half width (the same), to 0.01 mm (rows 2006, 3007). On the 2020 they are one value back-solved from the
  printed area 183 (ruling D): 2.90 against the 2.939 the drawing reads, a shift of 0.039 mm within the drawing's uncertainty of
  ±0.15 mm (half its line width); with 2.94 the area would be 181.96 mm², outside the 0.3 % band (rows 11, 12).
- The slot-floor centre groove is printed (0.3 deep, 120 degrees, "Common to All Series" on the 2019 US catalogue p.2686, S32;
  rows 1906, 2007, 3007), while the 2014 section drawings show it 0.3 × 0.6 (90 degrees).
- 2040: the central cavity between the two bore cores (walls at ±8, shoulders at ±2, R0.3 rounds), drawn but not dimensioned,
  measured from the drawing (row 2005); its roof and floor follow from the printed bore pitch 20 and core 8 (row 2004). The 2040
  drawing shows the lip tips sharp; the model rounds them with R0.3 as on the 2020 and in S5 p.756 (0.12 mm at most).
- 2060 and 2080 (S31 p.2688): the shoulders (±2) and R0.3 rounds of the central cavities, the cavity wall end (`d0`) and the slot floor
  half width (2.94, as the 2040) are drawn, not dimensioned (rows 4003, 4004); the cavity walls at ±8 follow from the printed leg 2 and
  the cavity roof and floor from the printed bore pitch 20 and core 8. The slot-floor groove follows the page's printed 0.3 depth at 120 degrees (width 1.04), while the same
  page's section drawing shows it 0.3 deep and 0.6 wide (row 4005; the same for the other three profiles, rows 1906, 2007, 3007). End tapping (3 holes on the 2060, 4 on the 2080) comes from the 2014 tapping table
  (S2 p.757): the 2019 alteration pages (P.2862 on) are not published as PDFs (row 4010). The 2019 fixed-length table prints 4000 only;
  the generator also accepts 1000 for every profile (row 4011).
- 4060 and 4080 (S31 p.2688): the cavities are drawn, not dimensioned, apart from the printed 8 x 8 core, the 4060's 1.5 web and lip 2, and
  the 4080's leg 3.5: the arm width, rounds, chamfer and keyhole openings are measured (row 5004). The web between a slot flank and the
  cavity flank is drawn 1.500 but is back-solved from each page's printed area within the drawing's uncertainty (+-0.209 mm): 1.576 on the
  4060, 1.453 on the 4080 (rows 5005 to 5007). The area therefore matches by construction; the moments are the independent evidence (4060
  larger +0.57 %, 4080 smaller +0.12 %, both inside the 1 % band and beyond the printed rounding). End tapping (4 holes per end; the
  table does not say which four of the 4080's eight bores) comes from the 2014 table (row 5012).
- 2040, 4040, 2060, 2080, 4060 and 4080: wrench access holes (refused as not modelled).
- Wrench access hole depth (modelled through the whole section).
- The M5 end thread is cosmetic; its designation and depth are printed (row 1905).
- `FL` / `FR` on the 5 series (the catalogue table lists the 6 and 8 series only).

The tapped hole is the printed pilot bore, O4.2 (the ISO tap drill of M5), never the nominal thread diameter, the same
convention as SolidCraft's own tapped hole.

## 4. The checker

`src/ext.py` reads the code into what the part must be, from `data/` only; it shares nothing with the reader or the design.
`src/check.py` measures the part SolidCraft inserted: the bounding box; slot mouth, cavity, lip, depth and core; the groove's
two flank planes (45 degrees on the 2014 profiles, the printed 120 degrees included on the 2060 and 2080), depth and width; the bores, the corner and lip-tip rounds; each thread's designation, depth and pilot
diameter; each wrench hole's diameter and position; on the 2040, 2060 and 2080 also the core, the leg, the cavity's width, height and wall length and the
depth of every slot; and the section area, mass per metre and moments against the printed
table (area within 0.3 %, moments within 1 %, mass within half a unit of the printed digit). SolidCraft's own inertia tensor of a plain
bar is compared with the printed moments up to 1000 mm only: for longer bars it drifts (on 0.57.0, 2040: -0.6 % at 1000 mm, -2.1 % at
4000 mm). `tools/check` runs it on every
code in `codes.txt` and checks that every `!CODE` is refused by both SolidCraft and the checker.

## Proof

`tools/proof HFS5-2020-500 --public` compares the inserted part with the catalogue drawing on p.529. The full proof, with every
dimension row, the spec check and our own pictures, is [PROOF-HFS5-2020-500.md](PROOF-HFS5-2020-500.md); it holds no vendor imagery. The page with MISUMI's
drawing, the overlay and the zoom stays local: `tools/proof HFS5-2020-500` regenerates it as `.proof/HFS5-2020-500/proof.pdf`
from the public catalogue. The summary below is what it found.

| Check | Catalogue | This part | Difference | Band |
|---|---|---|---|---|
| Outline against the p.529 drawing (both ways) | drawn, line 0.30 mm | max 0.110 mm to ours, 0.100 mm back | | half the line width (0.15 mm) |
| Sectional area, mm² | 183 (printed) | 182.95 (exact integral of the inserted end face; back-solved, see below) | −0.03 % | 0.3 % (3 printed figures) |
| Mass, kg/m (area × 2.72 g/cm³, A6N01SS-T5, back-solved: not independent) | 0.5 | 0.498 | | half a unit of the printed digit |
| Ix = Iy, mm⁴ | 7420 | 7444 | +0.33 % | 1 % |
| Ix + Iy from SolidCraft's own inertia tensor, mm⁴ | 14840 | 14824 | −0.11 % | 1 % |

The row above is made only for bars up to 1000 mm: SolidCraft's inertia tensor of a longer bar drifts from the section's
polar moment (2020 on 0.57.0: −1.4 % at 1500 mm, −3.3 % at 4000 mm). The band stays 1 %; Ix and Iy from the exact section
are checked at every length.
| Slot mouth, cavity, lip, depth, core, bore, corner radius | printed | equal | 0.000 | 0.005 mm |
| Groove depth and the 120 degree groove | printed (2019 p.2686) | equal | 0.02 mm | |
| Cavity wall end and floor half width (one value) | drawn, not printed: reads 2.939 | 2.90, back-solved from the printed area (ruling D) | −0.039 mm | ±0.15 mm (half the line width) |

The 2014 drawing's groove is 0.3 × 0.6 (90 degrees); the 2019 US catalogue p.2686 prints 0.3 and 120 degrees for every series, which takes
0.62 mm² out of the section over the four slots (0.36 mm² for the drawn one). With it and the drawn slot floor (half width 2.939, read at
0.001 mm) the section is 181.99 mm², 1.0 below the printed 183 and outside the 0.3 % band (lower edge 182.45). Ruling (D): the re-measure
does not close it, so the one drawn-only slot floor half width (d0 follows it, the flank closes at 45 degrees) is back-solved from the
printed area to 2.90, a shift of 0.039 mm against an uncertainty of ±0.15 mm (half the drawn line width); Ix = Iy and the mass stay in
band. The catalogue prints no section modulus and no density. Density is set per stated material (`data/materials.csv`,
`src/profiles.py density`): a printed value first; else one back-solved from that material's own printed mass and printed area
(A6N01SS-T5 and A6063SS-T5: 2.72 g/cm³ from the 2020 and 2040 rows; the 4040 is left out, see its conflict; A6N01SS-T5 or 6005A-T5, the 2060, 2080, 4060 and 4080 of the 2019 page: 2.71 g/cm³ from their own four rows, range 2.704 to 2.711, never pooled with the 2014 rows); else, when the printed
figures are too coarse (A6063S-T5: the 2020's one-decimal mass allows 2.46 to 3.01), the alloy's published nominal value (2.70 g/cm³,
Hydro's EN AW-6063 data sheet, S30). Never another alloy's value. The mass row is therefore a check of our area against the printed
area, not independent evidence. `tools/check` passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### HFS5-2040-500 (p.530)

`tools/proof HFS5-2040-500` against the p.530 drawing (`.proof/HFS5-2040-500/proof.pdf`, local only):

| Check | Catalogue | This part | Difference | Band |
|---|---|---|---|---|
| Outline against the p.530 drawing (both ways) | drawn, line 0.35 mm | max 0.125 mm to ours, 0.100 mm back, 95 % within 0.072 mm | | half the line width (0.176 mm) |
| Sectional area, mm² | 324 (printed) | 323.48 (exact integral of the inserted end face; 0.02 below the printed rounding) | −0.16 % | 0.3 % |
| Mass, kg/m (area × 2.72 g/cm³, A6N01SS-T5, back-solved: not independent) | 0.88 | 0.880 | 0.00 % | half a unit of the printed digit (0.005) |
| lx, mm⁴ (smaller) | 13580 | 13561 | −0.14 % | 1 % |
| ly, mm⁴ (larger) | 51300 | 51179 | −0.24 % | 1 % |
| Ix + Iy from SolidCraft's own inertia tensor, mm⁴ | 64880 | 64551 | −0.51 % | 1 % |
| Slot mouth, cavity, lip, depth, core 8, bore, bore pitch 20, corner radius | printed | equal | ≤ 0.001 mm | 0.005 mm |
| Cavity width and wall length, d0, floor half width | drawn, not printed | equal to the drawing's reading | ≤ 0.002 mm | (not independent) |
| Groove depth and the 120 degree groove | printed (2019 p.2686) | equal | 0.02 mm | |

The 0.125 mm is the lip tips: this drawing shows them sharp, the model rounds them with R0.3 (see not guaranteed). `tools/check`
passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

### HFS5-2060-500 and HFS5-2080-500 (2019 catalogue p.2688)

`tools/proof HFS5-2060-500 --public` and `tools/proof HFS5-2080-500 --public` against the 2019 page's drawings
([PROOF-HFS5-2060-500.md](PROOF-HFS5-2060-500.md), [PROOF-HFS5-2080-500.md](PROOF-HFS5-2080-500.md); the pages with the drawing stay local):

| Check | 2060 | 2080 | Band |
|---|---|---|---|
| Outline against the drawing (both ways) | max 0.110 / 0.100 mm, line 0.44 mm | max 0.111 / 0.101 mm, line 0.43 mm | half the line width |
| Sectional area, mm² (printed 464 / 605) | 464.99 (+0.21 %) | 606.50 (+0.25 %) | 0.3 % |
| Mass, kg/m (area × 2.71 g/cm³, back-solved: not independent) | 1.260 (printed 1.26) | 1.644 (printed 1.64) | half a unit of the printed digit |
| Smaller moment, mm⁴ (printed 19700 / 25600) | 19703 (+0.02 %) | 25845 (+0.96 %) | 1 % |
| Larger moment, mm⁴ (printed 159800 / 360000) | 159635 (-0.10 %) | 361089 (+0.30 %) | 1 % |
| Ix + Iy from SolidCraft's inertia tensor, mm⁴ | -0.31 % | +0.17 % | 1 % |
| Slot, lip, core, leg, bore, bore pitch, corner radius, groove depth and the 120 degree groove | printed | equal | 0.005 mm (0.02 mm groove) |

The 2080's smaller moment is near the band edge; the proof's note 9 and `sources.toml` row 4007 show why no conflict is declared. The
section drawing draws the groove 0.6 wide (90 degrees) while the Slot Bottom Details print 120 degrees; the printed value is used.
The 2019 end-tapping alteration pages are not published, so the tapping table of the 2014 catalogue (S2) is used. `tools/check`
passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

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
