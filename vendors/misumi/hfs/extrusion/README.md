# misumi.hfs.extrusion: MISUMI aluminium extrusions, 5 series 2020

Type the ordering code, get the part: `HFS5-2020-497.5-TPW-LEV-REH` inserts a 497.5 mm MISUMI 5 series 2020 extrusion, tapped
at both ends, with three vertical wrench access holes at the left end and three horizontal ones at the right, as a native,
parametric SolidCraft design. Every number comes from the MISUMI FA catalogue (2014, page 2-529 and the alteration pages
2-755 to 2-760) and is cited in `sources.toml`.

This generator models the **2020 profile only**. The 2040 and 4040 (page 2-530) are valid profiles that it refuses with "not
modelled yet"; each will be added in its own pull request with its own proof. The 6 series is refused as not modelled.

The generator has four pieces. Read them in this order.

| Piece | Where | What it does |
|---|---|---|
| 1. Code reader | `parametric/hfs-extrusion/generator.toml`, `generator.rhai`, `tables/` | SolidCraft runs it: an ordering code becomes a configuration row and parameter values, or a refusal that says why |
| 2. Design | `parametric/hfs-extrusion/hfs-extrusion.recipe.json` | the SolidCraft commands that make the parametric model (`tools/model` builds `hfs-extrusion.sc` from it) |
| 3. Sources | `data/*.csv`, `sources.toml` | every number, with its page and how it was read |
| 4. Checker | `src/` | reads the code and the catalogue tables on its own and measures the part SolidCraft inserted |

## 1. The ordering code and its reader

```
[K]<type>5-2020[-<length>][-<alteration>]...
```

| Field | Allowed values | Source |
|---|---|---|
| `K` prefix | fixed length: 1000 or 4000 mm, no alterations | S1 p.529 |
| type | `NFS5` `NFSB5` `HFS5` `HFSB5` `CAF5` `HFSY5`: material and finish only, the section is the same. Other 5 series types of the catalogue (`NFSF5`, `HFST5`, `HFSR5` ...) are different sections and are refused as not modelled | S1 p.529 |
| length | 50 to 4000 mm in 0.5 mm steps; tolerance ±0.5, or ±0.2 with `SC` (L ≤ 1500) | S1 p.529, S5 |
| `LTP` / `RTP` / `TPW` | end tapping, left / right / both ends: M5, depth 15, in the centre bore | S2 p.757 |
| `<L\|R><C\|W\|E><H\|V>` | wrench access holes at the left or right end: one, two or three holes, horizontal or vertical. First hole 10 mm from the end, then 20, then 20; diameter 7.35 | S3 p.759 |
| `FL` / `FR` | moves that end's wrench holes 3 mm toward the end (the table lists the 6 and 8 series only, so this is unverified on the 5 series and says so) | S3 p.760 |
| `SC` | high precision cut: tolerance only, no geometry | S5, S2 |
| refused, with a message | `LHP` / `RHP` / `HPW` heli-coil tapping, `CW` chamfer, `P` (crisscross) wrench holes, 45 degree cuts and the other S5 alterations; 2040 / 4040 (not modelled yet); the 6 series | S2, S3, S5 |

`generator.toml` holds the code template, `[K:fixed]{part_type}-{profile}[-{length}][-{alts}]`. `generator.rhai`
(`resolve`) checks the fields against `tables/` and returns the configuration row (`2020`) and the parameter values: `length`,
`tap_l`, `tap_r`, `wl_rows` / `wl_dir` / `wl_shift` and the same for the right end, and the wrench hole diameter. It also
writes the part number and the description, which names the source page, links MISUMI's product page and says which values
are measured from the drawing. `tables/` is written from `data/` by `tools/tables`, never by hand.

## 2. The design

`hfs-extrusion.recipe.json` is 73 SolidCraft commands, one per line:

1. **Parameters.** The section (`w`, `h`, `corner_r`, `tip_r`, `mouth`, `lip`, `cavity`, `d0`, `floor_half`, `depth`), each with
   a comment saying what it is and where it comes from; the code's values (`length`, `tap_l` ...); the wrench hole positions
   (`wh_h`, `wh_j`, `wh_k`, `wh_d`) and the hole positions derived from them.
2. **Profile2020.** One sketch on the YZ plane: the outline with four slots, every point an expression of the section
   parameters, `sketch.fillet` for the outer corners and the lip tips, and the centre bore. Each slot floor carries the
   centre V-groove read from the drawing (0.3 deep, 0.6 wide).
3. **Extrusion2020.** `solid.extrude` along +X by `length`.
4. **Taps.** A cosmetic M5 thread, depth 15, on the O4.2 pilot bore at each end (`TapL2020_1`, `TapR2020_1`).
5. **Wrench holes.** Twelve cylinder cuts, `Wrench<L|R><1-3><H|V>`, at the derived positions, diameter `wh_d`.
6. **Configuration.** One row, `2020`, holding the section values from `data/profiles.csv`. Rules switch the taps and wrench
   holes on from the parameters (`tap_l = 1` unsuppresses `TapL2020_1`; `wl_rows ≥ 2` with `wl_dir = 0` unsuppresses
   `WrenchL2H` ...), and keep `length` in 50 to 4000 mm, `K` lengths at 1000 or 4000 mm, and `wh_d` at 7.35 mm.

Another profile is another sketch, another extrusion and another row in this same design. A profile with a different topology
would get a second design folder beside this one, with its own recipe and reader (`docs/designs.md`).

## 3. Sources and what is not guaranteed

Every number is a row in `data/*.csv` that cites a document (`S1` the 2020 drawing and table, `S2` tapping, `S3` wrench holes,
`S5` alterations, `S22` the 2020 product table) and a page. `sources.toml` says, row by row, whether the number is **printed**
on the page, **measured** from the drawing at its own scale, or **derived**.

Not guaranteed (also listed in `generator.toml`):

- Two section values measured from the vector drawing rather than printed: where the slot cavity wall ends (`d0` 2.93) and the
  slot-floor half width (2.93), to 0.01 mm (rows 11, 12).
- The slot-floor centre groove, 0.3 deep × 0.6 wide: drawn on p.529 but not dimensioned, measured from the drawing (row 1906).
- Wrench access hole depth (modelled through the whole section).
- The M5 end thread is cosmetic; its designation and depth are printed (row 1905).
- `FL` / `FR` on the 5 series (the catalogue table lists the 6 and 8 series only).

The tapped hole is the printed pilot bore, O4.2 (the ISO tap drill of M5), never the nominal thread diameter, the same
convention as SolidCraft's own tapped hole.

## 4. The checker

`src/ext.py` reads the code into what the part must be, from `data/` only; it shares nothing with the reader or the design.
`src/check.py` measures the part SolidCraft inserted: the bounding box; slot mouth, cavity, lip, depth and core; the groove's
two 45 degree planes, depth and width; the bores, the corner and lip-tip rounds; each thread's designation, depth and pilot
diameter; each wrench hole's diameter and position; and the section area, mass per metre and moments against the printed
table (area within 0.3 %, moments within 1 %, mass within half a unit of the printed digit). `tools/check` runs it on every
code in `codes.txt` and checks that every `!CODE` is refused by both SolidCraft and the checker.

## Proof

`tools/proof HFS5-2020-500 --public` compares the inserted part with the catalogue drawing on p.529. The full proof, with every
dimension row, the spec check and our own pictures, is [PROOF-HFS5-2020-500.md](PROOF-HFS5-2020-500.md); it holds no vendor imagery. The page with MISUMI's
drawing, the overlay and the zoom stays local: `tools/proof HFS5-2020-500` regenerates it as `.proof/HFS5-2020-500/proof.pdf`
from the public catalogue. The summary below is what it found.

| Check | Catalogue | This part | Difference | Band |
|---|---|---|---|---|
| Outline against the p.529 drawing (both ways) | drawn, line 0.30 mm | max 0.007 mm apart | | half the line width |
| Sectional area, mm² | 183 (printed) | 182.47 (exact integral of the inserted end face) | −0.29 % | 0.3 % (3 printed figures) |
| Mass, kg/m (area × 2.70 g/cm³) | 0.5 | 0.49 | | half a unit of the printed digit |
| Ix = Iy, mm⁴ | 7420 | 7427 | +0.10 % | 1 % |
| Ix + Iy from SolidCraft's own inertia tensor, mm⁴ | 14840 | 14789 | −0.34 % | 1 % |

The row above is made only for bars up to 1000 mm: SolidCraft's inertia tensor of a longer bar drifts from the section's
polar moment (2020 on 0.57.0: −1.4 % at 1500 mm, −3.3 % at 4000 mm). The band stays 1 %; Ix and Iy from the exact section
are checked at every length.
| Slot mouth, cavity, lip, depth, core, bore, corner radius | printed | equal | 0.000 | 0.005 mm |
| Cavity wall end, floor half width, groove depth and width | drawn, not printed | equal to the drawing's reading | ≤ 0.001 mm | (not independent: read from this drawing) |

The printed area moved the wrong way with the groove: 183 is a whole number, so it means 182.5 to 183.5. Without the groove
the section is 182.83 (inside); with the four grooves (0.36 mm² in all) it is 182.47, just outside. MISUMI's printed area may
not include the groove, or the groove is smaller than drawn; it stays modelled from the drawing and marked, and the area is
within the 0.3 % band. The catalogue prints no section modulus and no density; the mass uses 2.70 g/cm³ here (2.71 in `src/check.py`, both inside
the A6063 / A6N01 range). `tools/check` passes every code in `codes.txt` on SolidCraft 0.55.0 and 0.57.0.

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
