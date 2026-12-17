# EGW-A drawn-only front wall audit

S15 G99TE24-2410 (2024), printed p.58, front section, 0.5 pt stroke;
PDF clip [63, 358, 157, 394] pt. W and H−H1 set independent axes.
Widths join the left/right endpoints of the straight outer sloping walls;
corner curves are excluded. These are drawn-only values, not printed dimensions.
The catalog reuses this schematic across sizes and loads. Ratios other than
1 indicate unequal axis scales. No back-solving, tuning or geometry-match claim.

| Size | Lower width mm | Upper width mm | Lower height above H1 mm | Upper height above H1 mm | Width uncertainty mm | Height uncertainty mm | x/y scale ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15 | 36.880140 | 41.729231 | 1.084093 | 10.610210 | 0.278876 | 0.293617 | 1.052861 |
| 20 | 41.844775 | 47.346627 | 1.223080 | 11.970494 | 0.316417 | 0.331260 | 1.046912 |
| 25 | 51.774043 | 58.581420 | 1.445458 | 14.146947 | 0.391499 | 0.391490 | 0.999977 |
| 30 | 63.831012 | 72.223669 | 1.779025 | 17.411627 | 0.482669 | 0.481833 | 0.998268 |
| 35 | 70.923347 | 80.248521 | 2.056998 | 20.132194 | 0.536299 | 0.557120 | 1.038822 |

Width uncertainty sums the two horizontal half-stroke bounds. These readings
do not locate the flange underside: printed T1 wins over the schematic.
The recipe consumes these widths and the endpoint heights in data/egw_walls.csv.
