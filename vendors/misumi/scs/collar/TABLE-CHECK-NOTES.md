# Collar table-check findings and remaining work

All five dimensional source PDFs are present in the cache. CSV data, runtime and tests are unchanged. Version remains 0.1.0 because this generator is new on the branch.

The map declares exact #118 notation rules on the 38 affected row/column mappings: 21 literal `NONE`/`Š` sentinel pairs and 17 ordered slash/parenthesized alternatives. No other comparisons are loosened. Existing colon ranges still compare both endpoints without rounding. CSV data and runtime are unchanged.

Expected remaining comparison categories after applying these rules: 2 underscore glyphs, 1 numeric mismatch, and 12 shared bore cells. All 15 are listed below with row identity, CSV and printed values, page, and PDF coordinates. The 268 unchecked selection diagnostics are listed separately and are not passes. No pass record is written while findings remain.

| CSV | Row | Column | Ours | Printed | Page | PDF coordinates |
|---|---|---|---|---|---|---|
| data/slit-standard.csv | D=18, B=10 | Z | 13:14 | 13_14 | 332 | x=348.386; body y=211.359..238.202 |
| data/slit-standard.csv | D=18, B=12 | Z | 13:14 | 13_14 | 332 | x=348.386; body y=211.359..238.202 |
| data/through-holes.csv | D=13, B=15 | S | 6.6 | 5.5 | 338 | x=342.938; body y=374.589..395.849 |
| data/through-holes.csv | D=20, B=10 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=12 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=15 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=20 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=25 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=30 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=10 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=12 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=15 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=20 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=25 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=30 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |

The full cached-PDF rerun and unit suite are queued for a build machine. Direct comparison checks confirm all 38 declared pairs pass and reject altered printed values. The expected remaining counts below retain the previous PDF extraction results; a fresh PDF run must confirm them.

## Unchecked cells

The current map covers each of the five printed dimension tables but is partial. The second pass expands individual column body bands to enclosing painted cell bounds wherever key selection remains unique; entries below name the remaining affected rows and columns. The checker does not independently bound key y positions and value y positions. No shared value was guessed from a neighboring row.

```text
slit-standard.csv D=3, B=8: shared key outside bore group or split star glyph; no unique key origin
slit-standard.csv D=4, B=8, W: 8: missing printed column W
slit-standard.csv D=5, B=8, M: 8: empty ruled cell for M
slit-standard.csv D=5, B=8, d: 8: empty ruled cell for d
slit-standard.csv D=5, B=8, R: 8: empty ruled cell for R
slit-standard.csv D=5, B=8, Y: 8: missing printed column Y
slit-standard.csv D=5, B=10, Y: 10: missing printed column Y
slit-standard.csv D=6, B=8, W: 8: missing printed column W
slit-standard.csv D=6, B=10, W: 10: missing printed column W
slit-standard.csv D=8, B=8, R: 8: empty ruled cell for R
slit-standard.csv D=8, B=8, W: 8: missing printed column W
slit-standard.csv D=8, B=10, W: 10: missing printed column W
slit-standard.csv D=8, B=12, D1: 12: empty ruled cell for D1
slit-standard.csv D=8, B=12, W: 12: missing printed column W
slit-standard.csv D=8, B=15, W: 15: missing printed column W
slit-standard.csv D=10, B=8, W: 8: missing printed column W
slit-standard.csv D=10, B=8, Y: 8: empty ruled cell for Y
slit-standard.csv D=10, B=10, W: 10: missing printed column W
slit-standard.csv D=10, B=10, Y: 10: empty ruled cell for Y
slit-standard.csv D=10, B=12, W: 12: missing printed column W
slit-standard.csv D=10, B=12, X: 12: empty ruled cell for X
slit-standard.csv D=10, B=12, Y: 12: empty ruled cell for Y
slit-standard.csv D=10, B=15, W: 15: missing printed column W
slit-standard.csv D=12, B=8, W: 8: missing printed column W
slit-standard.csv D=12, B=10, W: 10: missing printed column W
slit-standard.csv D=12, B=12, W: 12: missing printed column W
slit-standard.csv D=12, B=15, W: 15: missing printed column W
slit-standard.csv D=13, B=10, W: 10: missing printed column W
slit-standard.csv D=13, B=12, W: 12: missing printed column W
slit-standard.csv D=13, B=15, W: 15: missing printed column W
slit-standard.csv D=16, B=10, W: 10: missing printed column W
slit-standard.csv D=16, B=12, W: 12: missing printed column W
slit-standard.csv D=16, B=15, W: 15: missing printed column W
slit-standard.csv D=18, B=10, W: 10: missing printed column W
slit-standard.csv D=18, B=12, W: 12: missing printed column W
slit-standard.csv D=18, B=15, W: 15: missing printed column W
slit-standard.csv D=20, B=10, W: 10: missing printed column W
slit-standard.csv D=20, B=12, W: 12: missing printed column W
slit-standard.csv D=20, B=15, W: 15: missing printed column W
slit-standard.csv D=20, B=20, W: 20: missing printed column W
slit-standard.csv D=25, B=12, W: 12: missing printed column W
slit-standard.csv D=25, B=15, W: 15: missing printed column W
slit-standard.csv D=25, B=20, W: 20: missing printed column W
slit-standard.csv D=30, B=12, W: 12: missing printed column W
slit-standard.csv D=30, B=15, D1: 15: empty ruled cell for D1
slit-standard.csv D=30, B=15, W: 15: missing printed column W
slit-standard.csv D=30, B=15, X: 15: empty ruled cell for X
slit-standard.csv D=50, B=22, M: 22: missing printed column M
slit-standard.csv D=50, B=22, d: 22: missing printed column d
slit-standard.csv D=50, B=22, R: 22: missing printed column R
slit-standard.csv D=50, B=22, W: 22: missing printed column W
split-standard.csv D=3, B=8, M: 8: missing printed column M
split-standard.csv D=3, B=8, d: 8: missing printed column d
split-standard.csv D=3, B=8, R: 8: missing printed column R
split-standard.csv D=3, B=8, W: 8: missing printed column W
split-standard.csv D=4, B=8, W: 8: missing printed column W
split-standard.csv D=5, B=8, M: 8: empty ruled cell for M
split-standard.csv D=5, B=8, d: 8: empty ruled cell for d
split-standard.csv D=5, B=8, R: 8: empty ruled cell for R
split-standard.csv D=5, B=8, Y: 8: missing printed column Y
split-standard.csv D=5, B=10, Y: *10: missing printed column Y
split-standard.csv D=6, B=8, W: 8: missing printed column W
split-standard.csv D=6, B=10, W: *10: missing printed column W
split-standard.csv D=8, B=10, W: *10: missing printed column W
split-standard.csv D=8, B=12, D1: *12: empty ruled cell for D1
split-standard.csv D=8, B=12, W: *12: missing printed column W
split-standard.csv D=8, B=15, W: *15: missing printed column W
split-standard.csv D=10, B=8, W: *8: missing printed column W
split-standard.csv D=10, B=10, W: 10: missing printed column W
split-standard.csv D=10, B=12, W: *12: missing printed column W
split-standard.csv D=10, B=12, X: *12: empty ruled cell for X
split-standard.csv D=10, B=12, Y: *12: empty ruled cell for Y
split-standard.csv D=10, B=15, W: *15: missing printed column W
split-standard.csv D=12, B=8, W: *8: missing printed column W
split-standard.csv D=12, B=10, W: 10: missing printed column W
split-standard.csv D=12, B=12, W: *12: missing printed column W
split-standard.csv D=12, B=15, W: *15: missing printed column W
split-standard.csv D=13, B=10, W: 10: missing printed column W
split-standard.csv D=13, B=12, W: *12: missing printed column W
split-standard.csv D=13, B=15, W: *15: missing printed column W
split-standard.csv D=16, B=10, W: 10: missing printed column W
split-standard.csv D=16, B=12, W: *12: missing printed column W
split-standard.csv D=16, B=15, W: *15: missing printed column W
split-standard.csv D=18, B=10, W: *10: missing printed column W
split-standard.csv D=18, B=12, W: *12: missing printed column W
split-standard.csv D=18, B=15, W: *15: missing printed column W
split-standard.csv D=20, B=10, W: 10: missing printed column W
split-standard.csv D=20, B=12, W: *12: missing printed column W
split-standard.csv D=20, B=15, W: *15: missing printed column W
split-standard.csv D=25, B=15, W: *15: missing printed column W
split-standard.csv D=25, B=20, W: *20: missing printed column W
split-standard.csv D=25, B=20, Y: *20: empty ruled cell for Y
split-standard.csv D=30, B=20, W: *20: missing printed column W
counterbored.csv D=8, B=10: shared key outside bore group or split star glyph; no unique key origin
counterbored.csv D=10, B=10, W: 10: missing printed column W
counterbored.csv D=10, B=12, W: 12: missing printed column W
counterbored.csv D=10, B=15, W: 15: missing printed column W
counterbored.csv D=12, B=10, W: 10: missing printed column W
counterbored.csv D=12, B=12, W: 12: missing printed column W
counterbored.csv D=12, B=15, W: 15: missing printed column W
counterbored.csv D=13, B=10, W: 10: missing printed column W
counterbored.csv D=13, B=12, W: 12: missing printed column W
counterbored.csv D=13, B=12, Z: 12: empty ruled cell for Z
counterbored.csv D=13, B=15, W: 15: missing printed column W
counterbored.csv D=13, B=15, Z: 15: empty ruled cell for Z
counterbored.csv D=15, B=12, d1: 12: empty ruled cell for d1
counterbored.csv D=15, B=12, d2: 12: empty ruled cell for d2
counterbored.csv D=15, B=12, t: 12: empty ruled cell for t
counterbored.csv D=16, B=10, W: 10: missing printed column W
counterbored.csv D=16, B=12, W: 12: missing printed column W
counterbored.csv D=16, B=15, W: 15: missing printed column W
counterbored.csv D=20, B=12, W: 12: missing printed column W
counterbored.csv D=20, B=15, W: 15: missing printed column W
counterbored.csv D=25, B=12, W: 12: missing printed column W
counterbored.csv D=25, B=15: shared key outside bore group or split star glyph; no unique key origin
counterbored.csv D=30, B=15, W: 15: missing printed column W
counterbored.csv D=35, B=15: shared key outside bore group or split star glyph; no unique key origin
through-holes.csv D=8, B=8, W: 8: missing printed column W
through-holes.csv D=8, B=8, S: 8: empty ruled cell for S
through-holes.csv D=8, B=8, M1: 8: empty ruled cell for M1
through-holes.csv D=8, B=10, W: 10: missing printed column W
through-holes.csv D=8, B=12, D1: 12: empty ruled cell for D1
through-holes.csv D=8, B=12, W: 12: missing printed column W
through-holes.csv D=8, B=12, S: 12: empty ruled cell for S
through-holes.csv D=8, B=15, W: *15: missing printed column W
through-holes.csv D=10, B=8, W: 8: missing printed column W
through-holes.csv D=10, B=8, Y: 8: empty ruled cell for Y
through-holes.csv D=10, B=10, W: 10: missing printed column W
through-holes.csv D=10, B=10, Y: 10: empty ruled cell for Y
through-holes.csv D=10, B=12, W: 12: missing printed column W
through-holes.csv D=10, B=12, X: 12: empty ruled cell for X
through-holes.csv D=10, B=12, Y: 12: empty ruled cell for Y
through-holes.csv D=10, B=15, W: *15: missing printed column W
through-holes.csv D=12, B=8, W: 8: missing printed column W
through-holes.csv D=12, B=10, W: 10: missing printed column W
through-holes.csv D=12, B=12, W: 12: missing printed column W
through-holes.csv D=12, B=15, W: 15: missing printed column W
through-holes.csv D=13, B=10, W: 10: missing printed column W
through-holes.csv D=13, B=12, W: 12: missing printed column W
through-holes.csv D=13, B=15, W: *15: missing printed column W
through-holes.csv D=15, B=10, W: 10: missing printed column W
through-holes.csv D=15, B=12, W: 12: missing printed column W
through-holes.csv D=15, B=15, W: 15: missing printed column W
through-holes.csv D=20, B=10, W: 10: missing printed column W
through-holes.csv D=20, B=12, W: 12: missing printed column W
through-holes.csv D=20, B=15, W: 15: missing printed column W
through-holes.csv D=20, B=20, W: *20: missing printed column W
through-holes.csv D=20, B=25, W: *25: missing printed column W
through-holes.csv D=20, B=30, W: *30: missing printed column W
through-holes.csv D=25, B=12, W: 12: missing printed column W
through-holes.csv D=25, B=15, W: 15: missing printed column W
through-holes.csv D=25, B=15, Y: 15: empty ruled cell for Y
through-holes.csv D=25, B=20, W: *20: missing printed column W
through-holes.csv D=25, B=20, Y: *20: empty ruled cell for Y
through-holes.csv D=25, B=25, W: *25: missing printed column W
through-holes.csv D=25, B=25, Y: *25: empty ruled cell for Y
through-holes.csv D=25, B=30, W: *30: missing printed column W
through-holes.csv D=25, B=30, Y: *30: empty ruled cell for Y
through-holes.csv D=30, B=15, M: 15: empty ruled cell for M
through-holes.csv D=30, B=15, d: 15: empty ruled cell for d
through-holes.csv D=30, B=15, R: 15: empty ruled cell for R
through-holes.csv D=30, B=15, W: 15: missing printed column W
through-holes.csv D=30, B=15, S: 15: empty ruled cell for S
through-holes.csv D=30, B=20, D1: *20: missing printed column D1
through-holes.csv D=30, B=20, W: *20: missing printed column W
through-holes.csv D=30, B=20, X: *20: missing printed column X
through-holes.csv D=30, B=20, M1: *20: empty ruled cell for M1
through-holes.csv D=30, B=25, D1: *25: missing printed column D1
through-holes.csv D=30, B=25, W: *25: missing printed column W
through-holes.csv D=30, B=25, X: *25: missing printed column X
through-holes.csv D=30, B=25, M1: *25: empty ruled cell for M1
through-holes.csv D=30, B=30, D1: *30: missing printed column D1
through-holes.csv D=30, B=30, W: *30: missing printed column W
through-holes.csv D=30, B=30, X: *30: missing printed column X
through-holes.csv D=30, B=30, M1: *30: empty ruled cell for M1
through-holes.csv D=40, B=30, W: *30: missing printed column W
through-holes.csv D=40, B=30, M1: *30: missing printed column M1
through-holes.csv D=50, B=30, M1: *30: missing printed column M1
through-holes.csv D=18, B=10, W: 10: missing printed column W
through-holes.csv D=18, B=12, W: 12: missing printed column W
through-holes.csv D=18, B=15, W: 15: missing printed column W
through-holes.csv D=18, B=20, W: *20: missing printed column W
through-holes.csv D=18, B=25, W: *25: missing printed column W
through-holes.csv D=18, B=30, W: *30: missing printed column W
shoulder.csv D=3, Ds=6, B: 6: missing printed column B
shoulder.csv D=3, Ds=6, B1: 6: missing printed column B1
shoulder.csv D=3, Ds=6, M: 6: missing printed column M
shoulder.csv D=3, Ds=6, b: 6: missing printed column b
shoulder.csv D=3, Ds=6, d: 6: missing printed column d
shoulder.csv D=3, Ds=6, R: 6: missing printed column R
shoulder.csv D=3, Ds=6, W: 6: missing printed column W
shoulder.csv D=3, Ds=8, B: 8: missing printed column B
shoulder.csv D=3, Ds=8, B1: 8: missing printed column B1
shoulder.csv D=3, Ds=8, M: 8: missing printed column M
shoulder.csv D=3, Ds=8, b: 8: missing printed column b
shoulder.csv D=3, Ds=8, d: 8: missing printed column d
shoulder.csv D=3, Ds=8, R: 8: missing printed column R
shoulder.csv D=3, Ds=8, W: 8: missing printed column W
shoulder.csv D=4, Ds=6, B: 6: missing printed column B
shoulder.csv D=4, Ds=6, B1: 6: missing printed column B1
shoulder.csv D=4, Ds=6, M: 6: missing printed column M
shoulder.csv D=4, Ds=6, b: 6: missing printed column b
shoulder.csv D=4, Ds=6, d: 6: missing printed column d
shoulder.csv D=4, Ds=6, R: 6: missing printed column R
shoulder.csv D=4, Ds=6, W: 6: missing printed column W
shoulder.csv D=4, Ds=7, B: 7: missing printed column B
shoulder.csv D=4, Ds=7, B1: 7: missing printed column B1
shoulder.csv D=4, Ds=7, M: 7: missing printed column M
shoulder.csv D=4, Ds=7, b: 7: missing printed column b
shoulder.csv D=4, Ds=7, d: 7: missing printed column d
shoulder.csv D=4, Ds=7, R: 7: missing printed column R
shoulder.csv D=4, Ds=7, W: 7: missing printed column W
shoulder.csv D=5, Ds=8, D1: 8: missing printed column D1
shoulder.csv D=5, Ds=8, Y: 8: missing printed column Y
shoulder.csv D=6, Ds=8, B: 8: missing printed column B
shoulder.csv D=6, Ds=8, B1: 8: missing printed column B1
shoulder.csv D=6, Ds=8, M: 8: missing printed column M
shoulder.csv D=6, Ds=8, b: 8: missing printed column b
shoulder.csv D=6, Ds=8, d: 8: missing printed column d
shoulder.csv D=6, Ds=8, R: 8: missing printed column R
shoulder.csv D=6, Ds=8, W: 8: missing printed column W
shoulder.csv D=8, Ds=14, B: 14: missing printed column B
shoulder.csv D=8, Ds=14, B1: 14: missing printed column B1
shoulder.csv D=8, Ds=14, M: 14: missing printed column M
shoulder.csv D=8, Ds=14, b: 14: missing printed column b
shoulder.csv D=8, Ds=14, d: 14: missing printed column d
shoulder.csv D=8, Ds=14, R: 14: missing printed column R
shoulder.csv D=8, Ds=14, W: 14: missing printed column W
shoulder.csv D=8, Ds=14, Y: 14: missing printed column Y
shoulder.csv D=12, Ds=14, W: 14: missing printed column W
shoulder.csv D=12, Ds=14, Y: 14: missing printed column Y
shoulder.csv D=12, Ds=18, W: *18: missing printed column W
shoulder.csv D=15, Ds=18, B: *18: missing printed column B
shoulder.csv D=15, Ds=18, B1: *18: missing printed column B1
shoulder.csv D=15, Ds=18, M: *18: missing printed column M
shoulder.csv D=15, Ds=18, b: *18: missing printed column b
shoulder.csv D=15, Ds=18, d: *18: missing printed column d
shoulder.csv D=15, Ds=18, R: *18: missing printed column R
shoulder.csv D=15, Ds=21, B: *21: missing printed column B
shoulder.csv D=15, Ds=21, B1: *21: missing printed column B1
shoulder.csv D=15, Ds=21, M: *21: missing printed column M
shoulder.csv D=15, Ds=21, b: *21: missing printed column b
shoulder.csv D=15, Ds=21, d: *21: missing printed column d
shoulder.csv D=15, Ds=21, R: *21: missing printed column R
shoulder.csv D=17, Ds=21, B: *21: missing printed column B
shoulder.csv D=17, Ds=21, B1: *21: missing printed column B1
shoulder.csv D=17, Ds=21, D1: *21: missing printed column D1
shoulder.csv D=17, Ds=21, M: *21: missing printed column M
shoulder.csv D=17, Ds=21, b: *21: missing printed column b
shoulder.csv D=17, Ds=21, d: *21: missing printed column d
shoulder.csv D=17, Ds=21, R: *21: missing printed column R
shoulder.csv D=17, Ds=21, W: *21: missing printed column W
shoulder.csv D=17, Ds=21, X: *21: missing printed column X
shoulder.csv D=17, Ds=21, Y: *21: missing printed column Y
shoulder.csv D=17, Ds=21, Z: *21: missing printed column Z
shoulder.csv D=20, Ds=28, B: 28: missing printed column B
shoulder.csv D=20, Ds=28, B1: 28: missing printed column B1
shoulder.csv D=20, Ds=28, M: 28: missing printed column M
shoulder.csv D=20, Ds=28, b: 28: missing printed column b
shoulder.csv D=20, Ds=28, d: 28: missing printed column d
shoulder.csv D=20, Ds=28, R: 28: missing printed column R
shoulder.csv D=20, Ds=28, W: 28: missing printed column W
shoulder.csv D=25, Ds=28, W: 28: missing printed column W
shoulder.csv D=30, Ds=33, Y: 33: missing printed column Y
shoulder.csv D=40, Ds=45, B: 45: missing printed column B
shoulder.csv D=40, Ds=45, B1: 45: missing printed column B1
shoulder.csv D=40, Ds=45, b: 45: missing printed column b
shoulder.csv D=40, Ds=45, W: 45: missing printed column W
```

Through-hole D=18 and D=20: the bore cell prints both 18 and 20; literal concatenation 1820 cannot validate either member.

The five *-common.csv files contain drawing annotations, tolerances, formulas and accessory counts rather than keyed dimension-table rows; they are unchecked by this map. The *-types.csv files contain materials, finishes and availability metadata, not dimension rows; they are unchecked. migration.csv is an ordering-code audit, not a dimensional PDF source. slit-not-modeled.csv records exclusions and refusal reasons, not dimensions. Availability flags, type lists, uncertainty and ordering-conflict metadata are not compared.

## Rule review against the current implementation

- The shared bore cell on page 338 prints `18 20` for both sizes. Ordinary extraction concatenates the same-line fragments as `1820`. `merged_columns` bounds the candidates to their painted cell but does not interpret multiple members. `multiline` also joins same-line fragments without a separator; separate lines become `18 20`, which is still not a scalar bore. `list_index` selects only from a pipe-separated CSV list, not from the printed cell; `list_separator` does not change that behavior. The key is B, not D, in these mappings, so changing key selection would not validate D. No existing option checks exact membership of this shared printed cell. The 12 findings remain rather than accepting a substring or another cell. Runtime changes are outside this task.
- `csv_empty = "NONE"` with `empty_dash = "Š"` applies only to the 21 affected sentinel cells. `printed_alternative = "()"` with `list_separator = "/"` applies only to the 17 affected alternatives, retaining order, duplicates, and thread literals.
- The positioned extraction reports `13_14` at (342.5764, 226.6834) on page 332.
  Its text-show bytes are `31 33 5F 31 34`, font
  `/QDKFTV+HelveticaNeue-Condensed`, WinAnsi encoding with Differences only for
  codes 30 and 31. Code 0x5F therefore names `/underscore`, not the S35 tilde.
  No underscore range conversion is justified.
- W is printed at (250.21, 503.29) on page 338. W and Y are printed at
  (816.36, 465.54) and (849.99, 465.54) on page 347. A diagnostic saying
  "missing printed column" means no candidates in the selected body band;
  it does not prove the column is absent. Remaining such entries above are
  unchecked selection failures. Widening their bands introduces repeated keys
  or still leaves no value inside the enclosing ruled cell. The current map
  retains these failures rather than borrowing a different row. Body-column rule
  sampling is available, but does not authorize changing row selection or
  substituting values from adjacent ruled cells.

The numeric S discrepancy remains a finding, as do all unequal comparisons
listed above. The two Z cells print an underscore, not an authorized range glyph;
the S cell prints 5.5 while CSV records 6.6. Their coordinates are in the table. No pass record is manufactured while findings remain.

Geometry sampling remains capped at 200 codes for 271 recipe rows. Missing checks/ blocks lint and index publication; geometry checks and public proofs must run in CI or on a build machine. Version remains 0.1.0 because this generator is absent from origin/main.
