# EGW-B drawn-only front wall audit

S15 G99TE24-2410 (2024), printed p.59, front section, 0.5 pt stroke;
PDF clip [89, 349, 185, 384] pt. W and H−H1 set independent axes.
Widths join the left/right endpoints of the straight outer sloping walls;
corner curves are excluded. These are drawn-only values, not printed dimensions.
The catalog reuses this schematic across sizes and loads. Ratios other than
1 indicate unequal axis scales. No back-solving, tuning or geometry-match claim.

| Size | Lower width mm | Upper width mm | Lower height above H1 mm | Upper height above H1 mm | Width uncertainty mm | Height uncertainty mm | x/y scale ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15 | 36.880597 | 41.729261 | 1.084255 | 10.610213 | 0.276529 | 0.291153 | 1.052885 |
| 20 | 41.845293 | 47.346661 | 1.223262 | 11.970496 | 0.313754 | 0.328481 | 1.046936 |
| 25 | 51.774684 | 58.581462 | 1.445674 | 14.146950 | 0.388205 | 0.388205 | 1.000000 |
| 30 | 63.831802 | 72.223721 | 1.779291 | 17.411631 | 0.478608 | 0.477790 | 0.998291 |
| 35 | 70.924225 | 80.248579 | 2.057305 | 20.132199 | 0.531787 | 0.552445 | 1.038846 |

Width uncertainty sums the two horizontal half-stroke bounds. These readings
do not locate the flange underside: printed T1 wins over the schematic.
The recipe consumes these widths and the endpoint heights in data/egw_walls.csv.
