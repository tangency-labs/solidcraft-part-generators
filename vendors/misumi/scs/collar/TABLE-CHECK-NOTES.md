# Table-check coverage

`tools/table-check` compares the cells mapped in `table-check.toml` with the text of the cited catalog PDFs and reports no findings. The map covers 2234 of 2550 cells in the mapped columns. The 316 cells below are not compared by the tool, mostly because the printed cell is shared by several rows and has no unique row key (column W in particular).

Two exact cells are exempt as a cited misprint (p.332, D=18, B=10 and B=12, column Z prints `13_14`); see `data/conflicts.csv`.

The printed cell for R at D=8, B=8 on p.332 is empty; `data/slit-standard.csv` stores `BLANK`.

## Cells not compared

Each entry is D/B (or D/Ds on shoulder collars).

### data/counterbored.csv

- B: 8/10, 25/15, 35/15
- D: 8/10, 25/15, 35/15
- D1: 8/10, 25/15, 35/15
- M: 8/10, 25/15, 35/15
- P: 8/10, 25/15, 35/15
- R: 8/10, 25/15, 35/15
- W: 8/10, 10/10, 10/12, 10/15, 12/10, 12/12, 12/15, 13/10, 13/12, 13/15, 16/10, 16/12, 16/15, 20/12, 20/15, 25/12, 25/15, 30/15, 35/15
- X: 8/10, 25/15, 35/15
- Y: 8/10, 25/15, 35/15
- Z: 8/10, 13/12, 13/15, 25/15, 35/15
- d: 8/10, 25/15, 35/15
- d1: 8/10, 15/12, 25/15, 35/15
- d2: 8/10, 15/12, 25/15, 35/15
- t: 8/10, 15/12, 25/15, 35/15

### data/shoulder.csv

- B: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14, 40/17.5
- B1: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14, 40/17.5
- D1: 5/9, 17/11.5
- M: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14
- R: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14
- W: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 12/11.5, 12/11.5, 17/11.5, 20/14, 25/14, 40/17.5
- X: 17/11.5
- Y: 5/9, 8/11.5, 12/11.5, 17/11.5, 30/17.5
- Z: 17/11.5
- b: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14, 40/17.5
- d: 3/9, 3/9, 4/9, 4/9, 6/9, 8/11.5, 15/11.5, 15/11.5, 17/11.5, 20/14

### data/slit-standard.csv

- B: 3/8
- D: 3/8
- D1: 3/8, 8/12, 30/15
- M: 3/8, 5/8, 50/22
- R: 3/8, 5/8, 8/8, 50/22
- W: 3/8, 4/8, 6/8, 6/10, 8/8, 8/10, 8/12, 8/15, 10/8, 10/10, 10/12, 10/15, 12/8, 12/10, 12/12, 12/15, 13/10, 13/12, 13/15, 16/10, 16/12, 16/15, 18/10, 18/12, 18/15, 20/10, 20/12, 20/15, 20/20, 25/12, 25/15, 25/20, 30/12, 30/15, 50/22
- X: 3/8, 10/12, 30/15
- Y: 3/8, 5/8, 5/10, 10/8, 10/10, 10/12
- Z: 3/8
- d: 3/8, 5/8, 50/22

### data/split-standard.csv

- D1: 8/12
- M: 3/8, 5/8
- R: 3/8, 5/8
- W: 3/8, 4/8, 6/8, 6/10, 8/10, 8/12, 8/15, 10/8, 10/10, 10/12, 10/15, 12/8, 12/10, 12/12, 12/15, 13/10, 13/12, 13/15, 16/10, 16/12, 16/15, 18/10, 18/12, 18/15, 20/10, 20/12, 20/15, 25/15, 25/20, 30/20
- X: 10/12
- Y: 5/8, 5/10, 10/12, 25/20
- d: 3/8, 5/8

### data/through-holes.csv

- D1: 8/12, 30/20, 30/25, 30/30
- M: 30/15
- M1: 8/8, 30/20, 30/25, 30/30, 40/30, 50/30
- R: 30/15
- S: 8/8, 8/12, 30/15
- W: 8/8, 8/10, 8/12, 8/15, 10/8, 10/10, 10/12, 10/15, 12/8, 12/10, 12/12, 12/15, 13/10, 13/12, 13/15, 15/10, 15/12, 15/15, 20/10, 20/12, 20/15, 20/20, 20/25, 20/30, 25/12, 25/15, 25/20, 25/25, 25/30, 30/15, 30/20, 30/25, 30/30, 40/30, 18/10, 18/12, 18/15, 18/20, 18/25, 18/30
- X: 10/12, 30/20, 30/25, 30/30
- Y: 10/8, 10/10, 10/12, 25/15, 25/20, 25/25, 25/30
- d: 30/15

## Ordering codes left out because the catalog is unclear

The availability columns of all five pages were compared with the codes the generator accepts. Every accepted
code has a printed availability dot. These codes are refused, and can be added once their availability is confirmed:

- **p.347, aluminum shoulder collars (60 codes).** The type note says aluminum is available only for `*` sizes, and the
  footnote says `*` sizes are not available in aluminum. The steel and stainless dots on the same rows are clear, and those codes are accepted.
  `SCSNAW6-9`, `SCSLAW6-9`, `SCSNAB6-9`, `SCSLAB6-9`, `SCSNAW8-12`, `SCSLAW8-12`, `SCSNAB8-12`, `SCSLAB8-12`, `SCSNAW10-13`, `SCSLAW10-13`, `SCSNAW10-14`, `SCSLAW10-14`, `SCSNAB10-14`, `SCSLAB10-14`, `SCSNAW12-16`, `SCSLAW12-16`, `SCSNAB12-16`, `SCSLAB12-16`, `SCSNAW12-18`, `SCSLAW12-18`, `SCSNAW15-18`, `SCSLAW15-18`, `SCSNAB15-18`, `SCSLAB15-18`, `SCSNAW15-19`, `SCSLAW15-19`, `SCSNAB15-19`, `SCSLAB15-19`, `SCSNAW15-21`, `SCSLAW15-21`, `SCSNAW17-21`, `SCSLAW17-21`, `SCSNAB17-21`, `SCSLAB17-21`, `SCSNAW17-23`, `SCSLAW17-23`, `SCSNAB17-23`, `SCSLAB17-23`, `SCSNAW20-24`, `SCSLAW20-24`, `SCSNAW20-27`, `SCSLAW20-27`, `SCSNAW25-29`, `SCSLAW25-29`, `SCSNAW25-31`, `SCSLAW25-31`, `SCSNAB25-31`, `SCSLAB25-31`, `SCSNAW25-32`, `SCSLAW25-32`, `SCSNAW30-38`, `SCSLAW30-38`, `SCSNAB30-38`, `SCSLAB30-38`, `SCSNAW35-43`, `SCSLAW35-43`, `SCSNAB35-43`, `SCSLAB35-43`, `SCSNAW40-48`, `SCSLAW40-48`
- **p.337, `SSCSG12-15`.** Its availability cell prints `%` instead of a dot or a dash.
- **p.332, rows with values in parentheses (24 codes).** The page does not say which material or type the second value applies to.
  `SCS8-10`, `PSCS8-10`, `SSCS8-10`, `SCSA8-10`, `SCSAW8-10`, `SCSAB8-10`, `SCS20-15`, `PSCS20-15`, `SSCS20-15`, `SCSA20-15`, `SCSAW20-15`, `SCSAB20-15`, `SCS25-15`, `PSCS25-15`, `SSCS25-15`, `SCSA25-15`, `SCSAW25-15`, `SCSAB25-15`, `SCS8-8`, `PSCS8-8`, `SSCS8-8`, `SCSA8-8`, `SCSAW8-8`, `SCSAB8-8`
- **p.338, D=18 (27 codes).** The footnote says D18 is available for the 2-Tapped Type only, and the 2-Hole columns print dots for it.
  `SCSM18-10`, `PSCSM18-10`, `SSCSM18-10`, `SCSW18-10`, `PSCSW18-10`, `SSCSW18-10`, `SCSM18-12`, `PSCSM18-12`, `SSCSM18-12`, `SCSW18-12`, `PSCSW18-12`, `SSCSW18-12`, `SCSM18-15`, `PSCSM18-15`, `SSCSM18-15`, `SCSW18-15`, `PSCSW18-15`, `SSCSW18-15`, `SCSM18-20`, `PSCSM18-20`, `SSCSM18-20`, `SCSM18-25`, `PSCSM18-25`, `SSCSM18-25`, `SCSM18-30`, `PSCSM18-30`, `SSCSM18-30`
