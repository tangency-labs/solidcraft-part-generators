# HIWIN QE quiet low-profile guideway

Version 0.1.0 is an incomplete catalogue transcription, not a usable generator.
Insertion refuses every code. No Checked or Reviewed claim is made.

The source is HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-6.
Printed pages 116–118 give 30 block variants across sizes 15, 20, 25, 30 and 35.
`data/blocks.csv` expands merged printed cells; `data/dimensions.csv` records
one row per labelled numeric value. `sources.toml` cites each value.
The Python reader and Rhai catalogue validator implement the page 108 grammar and refuses special drawings,
bottom-mount rails without dimensions and invalid mounting combinations.

No geometry, public proof or preview has been built. The independent checker
fails missing dimension measurements; only mass is a declared GAP. The supplied pages give no density;
mass remains a GAP. Rail cut lengths and end distances need further evidence.
No vendor CAD, photographs, logos or page images are included.

Printed p.114 table 2-6-13 is transcribed in `data/protection.csv`: standard
SS and ZZ/DD/KK lengths for every size and load class. The checker selects
L by protection option and checks the parenthesised maximum separately as
L_max; the latter includes screws and seal lips, rather than the same envelope
as L. These are catalogue expectations awaiting independent model measurements.

Rhai validation now names the violated ordering rule before the geometry-readiness
refusal. Successful catalogue validation still refuses insertion; Rhai execution
and parity require CI, and no working geometry is claimed.
