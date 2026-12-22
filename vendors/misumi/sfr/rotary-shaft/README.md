# MISUMI D5 straight rotary shafts

Version 0.1.0: 5 mm straight rotary shafts from MISUMI's 2019 US catalog (p.854 and p.855), as used in Voron printers, plain
or with the catalog's set screw flat alteration. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or
images are included.

## Codes

`<type>5-<L>` for a plain shaft and `<type>5-<L>-FC<f>-G<g>` with a set screw flat. The type is one of twelve (the D
tolerance class and the material and surface treatment follow the type), `5` is the diameter D in millimeters, L is the
length in whole millimeters from 15 to 250, FC is the distance from the end face to the start of the flat and G the
flat's length (both in millimeters; G from 1 to 50 is printed; the catalog's own example FC10-G3 is a 3 mm flat starting 10 mm from the end).
FC of at least 1 and FC plus G of at most L are not printed: they are this generator's own geometric limits (a flat at FC 0 would
touch the end chamfer tangentially; a flat cannot run past the end).

| Types | D tolerance | Material and surface |
| --- | --- | --- |
| `NSFMR`, `SFMR`, `PSFMR`, `SSFMR` | h9 (cold-drawn) | 1045 steel, none / black oxide / electroless nickel; 304 stainless |
| `NSFHR`, `SFHR`, `PSFHR`, `SSFHR` | h7 (ground) | same |
| `NSFR`, `SFR`, `PSFR`, `SSFR` | g6 (ground) | same |

Valid codes: 12 types x 236 lengths = 2832 plain codes (`SFR5-60`), and every flat position within the limits above on each
of them (`SFR5-60-FC1-G20`). `codes.txt` builds the shortest, a middle and the longest length of every type plus a Voron
5x60 mm shaft with a flat in every type; `tests/test_misumi_sfr.py` reads every length of every type and sweeps the flat
positions against the code reader. The reader refuses any other code with the reason (a size other than D5, a length outside 15 to 250 mm,
G outside 1 to 50 mm, or a flat longer than the shaft).

## Voron rows covered

- Ø5 mm shaft (cut to length): `SFR5-60` and any other length 15 to 250 mm.
- Ø5x60 mm shaft, D cut: closest is `SFR5-60-FC1-G20`. The catalog's D-cut rotary shaft (`NSFRV`, `SFRV`, `PSFRV`, `SSFRV`,
  p.894) starts at D6, so it cannot cover a D5 shaft. What the catalog does print for D5 is the set screw flat alteration (a flat
  0.5 mm deep for D3 to D5), which is what this generator draws. The flat length the Voron list wants is not known (20 mm is an example only); the Voron row stays "closest" in `docs/voron-coverage.md`.

## What is modeled

- One revolved body along X from x = 0 to x = L, with the printed 2-C0.5 chamfer on both ends. With a flat, a plane cut on
  the +Y side, 0.5 mm below the surface, G long, starting FC from the x = 0 end.
- Printed and checked: D, L, the 0.5 mm chamfer (through the area of the end faces), the flat depth H, FC and G.
- Not modeled: the D tolerance band, circularity, straightness and surface roughness (all printed). Appearance, approximate (never
  checked): the chamfer's 45 degree angle and the square ends of the flat (`data/appearance.csv`). FC and G are read from the catalog's small drawing
  (FC the distance from the end, G the flat length), as its text only calls both 1 mm increments.

## Left out

- Other diameters (the catalog prints D2 to D50; only D5 is built here), the HFR and PHFR types (they print no D5),
  and the 0.1 mm length steps (only whole millimeters are offered).
- Every other alteration: keyways (not applicable to D2 to D5), two flats, a flat at an angle, a slit cam groove, a wrench
  flat, a retaining ring groove, a changed chamfer, a tighter L tolerance.
- FC of 0 and G below 1 mm: the catalog prints no lower limit; FC of at least 1 mm keeps the flat clear of the end chamfer.
- The catalog prints the D-cut shaft only from D6, so a catalog D-cut D5 is not offered.

The 2019 US catalog is the newest edition MISUMI serves as a text PDF.

- **0.1.1, changed:** a number with a leading zero (`SFR5-060`) is refused by the checker as SolidCraft already refused it; a length in 0.1 mm
  steps (`SFR5-60.5`) is refused as not modeled, and the FC 0 refusal says the limit is this generator's own.
- **0.1.2, changed:** a code that lacks one hyphen is refused with the code it stands for (`SFR560: did you mean SFR5-60?`), in the same
  words from SolidCraft and the checker. No accepted code changed.
- **0.1.3, added:** the proof page (`tools/proof SFR5-60-FC1-G20`), with a dimension line for L, D, C, FC, G and H. No part changed.

Not made, endorsed or checked by MISUMI.
