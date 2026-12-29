# Independent review (the Reviewed level)

A generator is **Reviewed** when someone who did not write it has re-read every dimension row against the cited catalog page, and
`review.toml` in the generator folder records that. `runtime/provenance.py` (`review_problems`) counts the review only when:

- every `[[dimension]]` id in `sources.toml` has a `[[row]]` whose verdict is `agree` or `corrected`;
- `reviewer` is set and differs from `author`, and `reviewer_kind` says what the reviewer was: `"ai"` or `"person"`;
- `sources_hash` equals the generator's current hash (`tools/provenance` prints it; any later change to `sources.toml` or `data/`
  voids the review until it is re-read).

```toml
reviewer_kind = "ai"                 # "ai" or "person": the generator page says "independent AI re-read" or names the person
reviewer = "who reviewed (a person, or an AI review lane named as such)"
author = "who wrote the generator"
date = "2026-11-27"
commit = "<the commit reviewed>"
sources_hash = "sha256:..."          # python3 -c 'from runtime import registry, provenance; ...' or PROVENANCE.md's stamp block
method = "Re-read each row against the cited page image; re-derived each table value; spot-built codes."

[[row]]
id = 89
verdict = "agree"                    # agree | corrected | disagree | unreadable
note = ""                            # what was compared; for "corrected", what changed and why (the fix itself is in data/ + sources.toml)
```

A `disagree` or `unreadable` row keeps the generator at Checked. A correction is made in `data/*.csv` / `sources.toml` with its
citation, `tools/check` re-run, and the row marked `corrected`; then `sources_hash` is taken from the corrected files.
Every generator page (PROVENANCE.md) carries a **Verified by** line built from this file: an AI review reads "independent AI re-read of every
dimension row against the cited pages (cell by cell, <date>); not reviewed by a person". A page never implies a person checked it
unless `reviewer_kind = "person"`.

## Printed minimum and maximum values

Some pages print only a limit, such as the smallest corner size `r min.` of a bearing. The part is then drawn at the printed limit, and the
check compares the part with that number. The row's name says so (`r1,2 (printed minimum) bore corner`), a GAP row says that the real shape and
size are not checked, and `sources.toml` says that the real one may be larger (or smaller, for a maximum). Such a row proves that the part
carries the printed number in the printed place, not that a real part measures exactly that. With all three in place the reviewer marks the row
`agree`; a row that calls the limit an exact size is a finding.

## Counting the holes

A recipe and its check are often written from one reading of the drawing. If that reading takes a circle for a bore, the recipe drills it
and the check asks for it, so the check passes. That happened: `HBLDSWT8-45` was merged with four bores the page does not show.

So the reviewer counts the holes on the page **before opening the recipe or the check**, and writes the number to `review.toml`:

```toml
[[holes]]
codes = "HBLDSWT8-45(-SET)?"         # a regular expression for the whole code; every valid code of codes.txt matches one entry
holes = 4
source = "S1"
page = "2820"
note = "two counterbored screw holes in each leg"
```

`tools/check` asks SolidCraft for the holes of the finished part (`inspect.holes`) and compares the two numbers; `runtime/holes.py` says
what counts as one hole. A part without holes has `holes = 0`; for a page that cannot be counted write `uncounted = "why, in one line"` in place of
`holes`, and the check reports it as never checked.
`holes` is what the page shows; what cannot be counted from it is named in the note. `not_modeled` says how many of them the part leaves out on purpose (the note says which, and
not_guaranteed or the README names them), and `list_splits` how many extra pieces SolidCraft's hole list makes of one split hole; the check
expects holes - not_modeled + list_splits. `uncounted` also covers a page that can be counted while the hole list leaves a bore out: the
reason then names the page's number and the row that measures the bore.
SolidCraft 0.55.0 does not list holes reliably, so the numbers are compared from 0.57.0 on. `tools/lint` wants the counts of every new generator. The generators from before are in
`tools/holes-exempt.toml`, which only gets shorter. If the numbers differ, look at the page again: never change the count to fit the part.

## Values no code builds

`tools/check` measures only what the codes in `codes.txt` build. The other rows of a design are read by `tools/row-check`, which runs on
every pull request: it compares each configuration row of the recipe, and each table of the code reader, with the `data/*.csv` cell it
stands for (`runtime/row_maps/<generator id>.toml` says which), and lists the rows no code builds with a code to add. Before you mark a
review:

- Read the generator's map as you read `sources.toml`: a parameter mapped to the wrong column would agree with the wrong number.
- Read each `unchecked` reason (`tools/row-check <folder> --all`). A printed dimension never belongs there.
- Spot-build codes from the unbuilt rows, not only from `codes.txt`.
- `tools/row-check-allow.toml` holds the known open differences, with date and reason. A generator with an entry there is not Reviewed.

It proves that the design holds the numbers in `data/`, not that `data/` holds the numbers on the page; that is what the re-read is for.

## The printed mass

Where the catalog prints a mass, `tools/mass-compare <folder>` compares it with the drawn part's volume times the density of the printed
material. Before you mark a review, read each line over its limit and its `why` (`runtime/mass_maps/<generator id>.toml`):

- "Hollow, declared" must also stand in `not_guaranteed`, and the page must show the hollow.
- "Open" means that nothing on the page explains the difference yet: read the dimensions of that row again first.
- "outside", "unread" and "missing" lines name what was not compared: codes in no group, rows no code reaches, rows without a printed mass.
- A `note` under a line says what the computed volume leaves out.
- The densities marked `nominal` in `runtime/densities.csv` are usual values, not printed ones; a few percent mean nothing.

A mass that agrees does not prove a shape, and one that differs does not disprove it. It is never a PASS row.

## Declared source conflicts

Sometimes a catalog contradicts itself. The printed dimensions, the printed area (or mass) and the printed moments cannot all be
true of one shape. A **declared source conflict** says so in the open instead of bending the model to fit one of them.
`skills/prove-a-part/SKILL.md` ("When the source contradicts itself") is the rule; this section is what a contributor does and what a
reviewer checks.

**The evidence it needs.** Numbers anyone can redo, shown in the `why` text before the claim is made. The worked case is HFS5-4040
(`vendors/misumi/hfs/extrusion/data/conflicts.csv`): the printed area is 472 mm2, but all material lies at least 11.08 mm from the
center. Taking out the 4.83 mm2 or more that 472 needs would lower Ix + Iy by at least 4.83 x 11.08^2 = 593 mm4. The printed moments
(8.89 x 10^4 each) allow a drop of at most 119. So no shape fits. The model follows the drawing and the moments, and the printed mass
agrees with the printed area, not with the section, so the mass row is declared too. Also sweep each drawn-only feature, and never
move one to close the gap.

**How to declare it.**

1. Add a row to the generator's `data/conflicts.csv`: `profile,row,why,source,page,status`.
2. Have `src/check.py` call `Rows.conflict(...)` for that row, passing the `why` text.
3. Leave that profile out of any back-solve that uses the conflicting figure.
4. Put the argument in the proof notes, and mark the part text.

**What CONFLICT does.**

- `tools/check`: the row is shown as CONFLICT, is not counted as a pass, and does not fail the code. The summary counts conflicts
  separately.
- `PROVENANCE.md`: a "Declared source conflicts" list gives each row and its reason.
- The proof page and its summary: the row reads CONFLICT, the verdict names it, and it is never counted as a match.

**It fails once the value is back in band.** If the measured value comes within its tolerance, the row FAILS (`STALE CONFLICT` on
the proof) and says to remove the declaration. A stale declaration cannot hide anything.

**Reviewers.** Redo the arithmetic against the cited page. Check that the declaration covers only the rows that truly conflict and
that nothing was moved to make a row pass.

**It needs two printed values for the same feature.** Before calling two numbers a conflict, find both dimension lines on the
drawing and name the feature each one ends at. HIWIN blocks are the usual trap: K1 runs from the mounting hole to the round port in
the top of the end cap, K2 from the end of the steel body to the screw in its side. They are two features, so K1 does not have to
equal (L1 - C)/2 + K2. In the same way H2 locates the end port and H3 the side screw. T ends at the small step on the side of the block, not at the
bottom of a hole. Model and checker share a misreading easily, so judge each letter from the drawing before reading the code. Model each feature at its own dimension.

### Letters and features

Comparing numbers does not find a right number on the wrong feature. In December 2026 a dozen such errors turned up that
every spec check had passed: head height and hex socket swapped, a thread that stopped at a side step, a center hole as
deep as the outer ones, end caps as wide as the flange. The checker had the recipe's misreading built in each time.

1. **Two readings.** Before looking at the recipe, the reader and the checker, write down for every printed letter the feature its
   extension lines end at, with the page. Whoever wrote the recipe does not write this list.
2. **Follow the number.** Take each value from `data/` through the code reader and the recipe to the face, edge or depth it drives,
   by calculation, for one small and one large size. Labels, row texts and the checker are not evidence.
3. **The checker measures the feature**: the depth of the hole, the width of the cap, the corner of the flange. A row that repeats
   the parameter given to the recipe proves nothing. Read a depth from flat faces; the centroid of a curved wall is only good to
   about 0.004 mm.
4. **Left and right.** A mirrored part has every number right. Name three directions on the page (up, the end you look from, and the
   side a screw, port or slit is on) and compare them with the recipe in words. The checker measures that side with its sign, not
   as a distance. In December 2026 this found a clamp screw and lubrication ports on the wrong side.
5. **Look hardest at**: thread depth against through holes, center holes against outer holes, steel body against overall length,
   across flats against across corners, height above the seat against total height, seats that are open to one side.
5. A letter that a feature needs but the page does not give for it is not borrowed from a neighbor. Measure it from the drawing at
   a checked scale and mark it measured, or leave it out and say so.

**A printed dimension stops the work.** A conflict in a printed-dimensioned feature, not just a printed total, is not declared
on your own. Stop and report it to the reviewer; it becomes a declared source conflict only when the reviewer agrees.

## Newer editions of a page

MISUMI's server keeps the first edition of a page and adds later ones with the suffix `_001`, `_002` and so on (`2019_US_0398.pdf`, `2019_US_0398_001.pdf`). Cite the highest number that exists. One PDF holds two printed pages: compare the page that is cited, because the change is often on the facing one.
