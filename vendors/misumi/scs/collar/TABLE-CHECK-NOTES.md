# Collar table-check findings and remaining work

All five dimensional source PDFs are present in the cache. CSV data, runtime and tests are unchanged. Version remains 0.1.0 because this generator is new on the branch.

A clean pass record is blocked by the comparisons below. No unequal printed values are equated. Range colons, slash-separated alternatives, and NONE versus a printed dash remain strict comparison failures, not confirmed numeric defects. The second pass adds 257 mappings using the enclosing drawn rules to extend each column’s body band; repeated keys still fail rather than borrowing another row.

| CSV | Row | Column | Ours | Printed | Page | PDF coordinates |
|---|---|---|---|---|---|---|
| data/slit-standard.csv | D=4, B=8 | Z | 3.5:6 | 3.5Œ6 | 332 | x=348.386; body y=461.900..470.848 |
| data/slit-standard.csv | D=5, B=8 | Z | 5:6.5 | 5Œ6.5 | 332 | x=348.386; body y=444.004..461.900 |
| data/slit-standard.csv | D=5, B=10 | Z | 6:7 | 6Œ7 | 332 | x=348.386; body y=444.004..461.900 |
| data/slit-standard.csv | D=6, B=8 | Z | 6:6.5 | 6Œ6.5 | 332 | x=348.386; body y=426.108..444.004 |
| data/slit-standard.csv | D=6, B=10 | Z | 6:6.5 | 6Œ6.5 | 332 | x=348.386; body y=426.108..444.004 |
| data/slit-standard.csv | D=8, B=8 | X | 8/7 | 8 (7) | 332 | x=289.754; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=8 | Z | 7:9 | 7Œ9 | 332 | x=348.386; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=10 | M | M4/M4 | M4 (M4) | 332 | x=172.154; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=10 | d | 4.5/3.4 | 4.5 (3.4) | 332 | x=202.118; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=10 | R | 3.75/3 | 3.75 (3) | 332 | x=231.200; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=10 | X | 8/7 | 8 (7) | 332 | x=289.754; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=10 | Z | 7:9 | 7Œ9 | 332 | x=348.386; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=12 | Z | 7:10 | 7Œ10 | 332 | x=348.386; body y=390.317..426.108 |
| data/slit-standard.csv | D=8, B=15 | Z | 7:10 | 7Œ10 | 332 | x=348.386; body y=390.317..426.108 |
| data/slit-standard.csv | D=10, B=8 | Z | 8:10 | 8Œ10 | 332 | x=348.386; body y=354.525..390.317 |
| data/slit-standard.csv | D=10, B=10 | Z | 8:10 | 8Œ10 | 332 | x=348.386; body y=354.525..390.317 |
| data/slit-standard.csv | D=10, B=12 | Z | 8:10 | 8Œ10 | 332 | x=348.386; body y=354.525..390.317 |
| data/slit-standard.csv | D=10, B=15 | Z | 8:12 | 8Œ12 | 332 | x=348.386; body y=354.525..390.317 |
| data/slit-standard.csv | D=12, B=8 | Z | 9:10 | 9Œ10 | 332 | x=348.386; body y=318.733..354.525 |
| data/slit-standard.csv | D=12, B=10 | Z | 9:10 | 9Œ10 | 332 | x=348.386; body y=318.733..354.525 |
| data/slit-standard.csv | D=12, B=12 | Z | 9:10 | 9Œ10 | 332 | x=348.386; body y=318.733..354.525 |
| data/slit-standard.csv | D=12, B=15 | Z | 9:12 | 9Œ12 | 332 | x=348.386; body y=318.733..354.525 |
| data/slit-standard.csv | D=13, B=12 | Z | 10:12 | 10Œ12 | 332 | x=348.386; body y=291.890..318.733 |
| data/slit-standard.csv | D=13, B=15 | Z | 10:12 | 10Œ12 | 332 | x=348.386; body y=291.890..318.733 |
| data/slit-standard.csv | D=15, B=12 | Z | 11:13 | 11Œ13 | 332 | x=348.386; body y=265.046..291.890 |
| data/slit-standard.csv | D=15, B=15 | Z | 11:13 | 11Œ13 | 332 | x=348.386; body y=265.046..291.890 |
| data/slit-standard.csv | D=16, B=10 | Z | 11:12 | 11Œ12 | 332 | x=348.386; body y=238.202..265.046 |
| data/slit-standard.csv | D=16, B=12 | Z | 11:12 | 11Œ12 | 332 | x=348.386; body y=238.202..265.046 |
| data/slit-standard.csv | D=16, B=15 | Z | 11:13 | 11Œ13 | 332 | x=348.386; body y=238.202..265.046 |
| data/slit-standard.csv | D=18, B=10 | Z | 13:14 | 13_14 | 332 | x=348.386; body y=211.359..238.202 |
| data/slit-standard.csv | D=18, B=12 | Z | 13:14 | 13_14 | 332 | x=348.386; body y=211.359..238.202 |
| data/slit-standard.csv | D=18, B=15 | Z | 13:15 | 13Œ15 | 332 | x=348.386; body y=211.359..238.202 |
| data/slit-standard.csv | D=20, B=10 | Z | 13:14 | 13Œ14 | 332 | x=348.386; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=12 | Z | 13:14 | 13Œ14 | 332 | x=348.386; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | D1 | 45/40 | 45 (40) | 332 | x=142.572; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | M | M6/M5 | M6 (M5) | 332 | x=172.154; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | d | 6.6/5.5 | 6.6 (5.5) | 332 | x=202.118; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | R | 6/4.5 | 6 (4.5) | 332 | x=231.200; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | X | 15/14 | 15 (14) | 332 | x=289.754; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | Y | 8/7 | 8 (7) | 332 | x=319.052; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=15 | Z | 13:15 | 13Œ15 | 332 | x=348.386; body y=175.567..211.359 |
| data/slit-standard.csv | D=20, B=20 | Z | 13:15 | 13Œ15 | 332 | x=348.386; body y=175.567..211.359 |
| data/slit-standard.csv | D=25, B=12 | Z | 16:18 | 16Œ18 | 332 | x=348.386; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | D1 | 50/45 | 50 (45) | 332 | x=142.572; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | M | M6/M5 | M6 (M5) | 332 | x=172.154; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | d | 6.6/5.5 | 6.6 (5.5) | 332 | x=202.118; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | R | 6/4.5 | 6 (4.5) | 332 | x=231.200; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | X | 18/17 | 18 (17) | 332 | x=289.754; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | Y | 10/7 | 10 (7) | 332 | x=319.052; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=15 | Z | 16:18 | 16Œ18 | 332 | x=348.386; body y=148.723..175.567 |
| data/slit-standard.csv | D=25, B=20 | Z | 16:20 | 16Œ20 | 332 | x=348.386; body y=148.723..175.567 |
| data/slit-standard.csv | D=30, B=12 | Z | 18:20 | 18Œ20 | 332 | x=348.386; body y=130.827..148.723 |
| data/slit-standard.csv | D=30, B=15 | Z | 18:21 | 18Œ21 | 332 | x=348.386; body y=130.827..148.723 |
| data/slit-standard.csv | D=80, B=32 | Z | NONE | Š | 332 | x=348.386; body y=86.088..95.036 |
| data/counterbored.csv | D=6, B=8 | Z | 6:8 | 6Œ8 | 337 | x=970.916; body y=486.006..500.406 |
| data/counterbored.csv | D=6, B=10 | Z | 6:8 | 6Œ8 | 337 | x=970.916; body y=486.006..500.406 |
| data/counterbored.csv | D=8, B=8 | Z | 7:9 | 7Œ9 | 337 | x=970.916; body y=471.606..486.006 |
| data/counterbored.csv | D=10, B=10 | Z | 10:11 | 10Œ11 | 337 | x=970.916; body y=450.006..471.606 |
| data/counterbored.csv | D=10, B=12 | Z | 10:11 | 10Œ11 | 337 | x=970.916; body y=450.006..471.606 |
| data/counterbored.csv | D=10, B=15 | Z | 11:12 | 11Œ12 | 337 | x=970.916; body y=450.006..471.606 |
| data/counterbored.csv | D=12, B=10 | Z | 10:12 | 10Œ12 | 337 | x=970.916; body y=428.406..450.006 |
| data/counterbored.csv | D=12, B=12 | Z | 10:12 | 10Œ12 | 337 | x=970.916; body y=428.406..450.006 |
| data/counterbored.csv | D=12, B=15 | Z | 11:13 | 11Œ13 | 337 | x=970.916; body y=428.406..450.006 |
| data/counterbored.csv | D=13, B=10 | Z | 10:11 | 10Œ11 | 337 | x=970.916; body y=406.806..428.406 |
| data/counterbored.csv | D=15, B=12 | Z | 11:13 | 11Œ13 | 337 | x=970.916; body y=392.406..406.806 |
| data/counterbored.csv | D=15, B=15 | Z | 11:13 | 11Œ13 | 337 | x=970.916; body y=392.406..406.806 |
| data/counterbored.csv | D=16, B=10 | Z | 11:12 | 11Œ12 | 337 | x=970.916; body y=370.806..392.406 |
| data/counterbored.csv | D=16, B=12 | Z | 12:13 | 12Œ13 | 337 | x=970.916; body y=370.806..392.406 |
| data/counterbored.csv | D=20, B=12 | Z | 13:14 | 13Œ14 | 337 | x=970.916; body y=349.206..370.806 |
| data/counterbored.csv | D=20, B=15 | Z | 14:15 | 14Œ15 | 337 | x=970.916; body y=349.206..370.806 |
| data/counterbored.csv | D=20, B=20 | Z | 14:15 | 14Œ15 | 337 | x=970.916; body y=349.206..370.806 |
| data/counterbored.csv | D=25, B=12 | Z | 14:16 | 14Œ16 | 337 | x=970.916; body y=334.806..349.206 |
| data/through-holes.csv | D=6, B=8 | Z | 6:6.5 | 6Œ6.5 | 338 | x=320.054; body y=480.888..495.061 |
| data/through-holes.csv | D=6, B=10 | Z | 6:6.5 | 6Œ6.5 | 338 | x=320.054; body y=480.888..495.061 |
| data/through-holes.csv | D=8, B=8 | Z | 7:9 | 7Œ9 | 338 | x=320.054; body y=452.541..480.888 |
| data/through-holes.csv | D=8, B=10 | Z | 7:9 | 7Œ9 | 338 | x=320.054; body y=452.541..480.888 |
| data/through-holes.csv | D=8, B=12 | Z | 7:10 | 7Œ10 | 338 | x=320.054; body y=452.541..480.888 |
| data/through-holes.csv | D=8, B=15 | Z | 7:10 | 7Œ10 | 338 | x=320.054; body y=452.541..480.888 |
| data/through-holes.csv | D=8, B=15 | M1 | NONE | Š | 338 | x=387.374; body y=452.541..480.888 |
| data/through-holes.csv | D=10, B=8 | Z | 8:10 | 8Œ10 | 338 | x=320.054; body y=424.195..452.541 |
| data/through-holes.csv | D=10, B=10 | Z | 8:10 | 8Œ10 | 338 | x=320.054; body y=424.195..452.541 |
| data/through-holes.csv | D=10, B=12 | Z | 8:10 | 8Œ10 | 338 | x=320.054; body y=424.195..452.541 |
| data/through-holes.csv | D=10, B=15 | Z | 8:12 | 8Œ12 | 338 | x=320.054; body y=424.195..452.541 |
| data/through-holes.csv | D=10, B=15 | M1 | NONE | Š | 338 | x=387.374; body y=424.195..452.541 |
| data/through-holes.csv | D=12, B=8 | Z | 9:10 | 9Œ10 | 338 | x=320.054; body y=395.849..424.195 |
| data/through-holes.csv | D=12, B=10 | Z | 9:10 | 9Œ10 | 338 | x=320.054; body y=395.849..424.195 |
| data/through-holes.csv | D=12, B=12 | Z | 9:10 | 9Œ10 | 338 | x=320.054; body y=395.849..424.195 |
| data/through-holes.csv | D=12, B=15 | Z | 9:12 | 9Œ12 | 338 | x=320.054; body y=395.849..424.195 |
| data/through-holes.csv | D=13, B=12 | Z | 10:12 | 10Œ12 | 338 | x=320.054; body y=374.589..395.849 |
| data/through-holes.csv | D=13, B=15 | Z | 10:12 | 10Œ12 | 338 | x=320.054; body y=374.589..395.849 |
| data/through-holes.csv | D=13, B=15 | S | 6.6 | 5.5 | 338 | x=342.938; body y=374.589..395.849 |
| data/through-holes.csv | D=13, B=15 | M1 | NONE | Š | 338 | x=387.374; body y=374.589..395.849 |
| data/through-holes.csv | D=15, B=10 | Z | 10:11 | 10Œ11 | 338 | x=320.054; body y=353.329..374.589 |
| data/through-holes.csv | D=15, B=12 | Z | 11:13 | 11Œ13 | 338 | x=320.054; body y=353.329..374.589 |
| data/through-holes.csv | D=15, B=15 | Z | 11:13 | 11Œ13 | 338 | x=320.054; body y=353.329..374.589 |
| data/through-holes.csv | D=16, B=10 | Z | 11:12 | 11Œ12 | 338 | x=320.054; body y=332.069..353.329 |
| data/through-holes.csv | D=16, B=12 | Z | 11:12 | 11Œ12 | 338 | x=320.054; body y=332.069..353.329 |
| data/through-holes.csv | D=16, B=15 | Z | 11:13 | 11Œ13 | 338 | x=320.054; body y=332.069..353.329 |
| data/through-holes.csv | D=20, B=15 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=20 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=20 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=25 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=25 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=30 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=30 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/through-holes.csv | D=25, B=15 | Z | 16:18 | 16Œ18 | 338 | x=320.054; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=20 | Z | 16:20 | 16Œ20 | 338 | x=320.054; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=20 | M1 | NONE | Š | 338 | x=387.374; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=25 | Z | 16:20 | 16Œ20 | 338 | x=320.054; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=25 | M1 | NONE | Š | 338 | x=387.374; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=30 | Z | 16:20 | 16Œ20 | 338 | x=320.054; body y=254.116..289.549 |
| data/through-holes.csv | D=25, B=30 | M1 | NONE | Š | 338 | x=387.374; body y=254.116..289.549 |
| data/through-holes.csv | D=30, B=15 | Z | 18:20 | 18Œ20 | 338 | x=320.054; body y=225.770..254.116 |
| data/through-holes.csv | D=30, B=20 | Z | 18:21 | 18Œ21 | 338 | x=320.054; body y=225.770..254.116 |
| data/through-holes.csv | D=30, B=25 | Z | 18:21 | 18Œ21 | 338 | x=320.054; body y=225.770..254.116 |
| data/through-holes.csv | D=30, B=30 | Z | 18:21 | 18Œ21 | 338 | x=320.054; body y=225.770..254.116 |
| data/through-holes.csv | D=35, B=15 | M1 | NONE | Š | 338 | x=387.374; body y=197.423..225.770 |
| data/through-holes.csv | D=35, B=20 | M1 | NONE | Š | 338 | x=387.374; body y=197.423..225.770 |
| data/through-holes.csv | D=35, B=25 | M1 | NONE | Š | 338 | x=387.374; body y=197.423..225.770 |
| data/through-holes.csv | D=35, B=30 | M1 | NONE | Š | 338 | x=387.374; body y=197.423..225.770 |
| data/through-holes.csv | D=18, B=15 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=20 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=20 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=25 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=25 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=30 | Z | 13:15 | 13Œ15 | 338 | x=320.054; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=30 | M1 | NONE | Š | 338 | x=387.374; body y=289.549..332.069 |
| data/shoulder.csv | D=3, Ds=5 | Z | 3:5 | 3Œ5 | 347 | x=866.563; body y=434.664..453.715 |
| data/shoulder.csv | D=3, Ds=6 | Z | 3:5 | 3Œ5 | 347 | x=866.563; body y=434.664..453.715 |
| data/shoulder.csv | D=3, Ds=8 | Z | 3:5 | 3Œ5 | 347 | x=866.563; body y=434.664..453.715 |
| data/shoulder.csv | D=4, Ds=6 | Z | 3.5:6 | 3.5Œ6 | 347 | x=866.563; body y=422.106..434.664 |
| data/shoulder.csv | D=4, Ds=7 | Z | 3.5:6 | 3.5Œ6 | 347 | x=866.563; body y=422.106..434.664 |
| data/shoulder.csv | D=5, Ds=7 | Z | 5:6.5 | 5Œ6.5 | 347 | x=866.563; body y=404.405..422.106 |
| data/shoulder.csv | D=5, Ds=8 | Z | 5:6.5 | 5Œ6.5 | 347 | x=866.563; body y=404.405..422.106 |
| data/shoulder.csv | D=6, Ds=8 | Z | 6:6.5 | 6Œ6.5 | 347 | x=866.563; body y=385.568..404.405 |
| data/shoulder.csv | D=6, Ds=9 | Z | 6:6.5 | 6Œ6.5 | 347 | x=866.563; body y=385.568..404.405 |
| data/shoulder.csv | D=6, Ds=12 | Z | 6:6.5 | 6Œ6.5 | 347 | x=866.563; body y=385.568..404.405 |
| data/shoulder.csv | D=8, Ds=11 | Z | 7:9 | 7Œ9 | 347 | x=866.563; body y=366.731..385.568 |
| data/shoulder.csv | D=8, Ds=12 | Z | 7:9 | 7Œ9 | 347 | x=866.563; body y=366.731..385.568 |
| data/shoulder.csv | D=8, Ds=14 | Z | 7:9 | 7Œ9 | 347 | x=866.563; body y=366.731..385.568 |
| data/slit-standard.csv | D=15, B=10 | Z | 10:12 | 10Œ12 | 332 | x=348.386; body y=265.046..309.785 |
| data/slit-standard.csv | D=60, B=22 | Z | NONE | Š | 332 | x=348.386; body y=77.140..103.984 |
| data/slit-standard.csv | D=100, B=36 | Z | NONE | Š | 332 | x=348.386; body y=77.140..103.984 |
| data/counterbored.csv | D=16, B=15 | Z | 13:14 | 13Œ14 | 337 | x=970.916; body y=363.606..392.406 |
| data/through-holes.csv | D=20, B=10 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=12 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=15 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=20 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=25 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=20, B=30 | D | 20 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=40, B=18 | M1 | NONE | Š | 338 | x=387.374; body y=169.077..247.029 |
| data/through-holes.csv | D=50, B=22 | M1 | NONE | Š | 338 | x=387.374; body y=169.077..247.029 |
| data/through-holes.csv | D=18, B=10 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=12 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=15 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=20 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=25 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |
| data/through-holes.csv | D=18, B=30 | D | 18 | 1820 | 338 | x=108.045; body y=289.549..332.069 |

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

Remaining work: resolve the rule limitations below before ranges, alternatives and sentinel dashes can pass; resolve remaining unchecked key selections and review the numeric discrepancies against the cited drawn bounds. Then rerun the comparison and --verify. Runtime and CSV changes are outside this change’s authorized scope.

Geometry sampling remains capped at 200 codes for 271 recipe rows. Missing checks/ blocks lint and index publication; geometry checks and public proofs must run in CI or on a build machine.

## Rule limitations verified against the current implementation

- `range_part` selects a printed endpoint only. The CSV expectation is still
  `normalize(ours)`, so `3.5:6` remains a literal, not either endpoint. Missing:
  a CSV endpoint selector with validation of the complete colon pair. Neither
  `value_templates` nor Python format strings can split that cell. Both endpoints
  must be checked; hard-coded endpoint templates would bypass the CSV evidence.
- `list_index` splits CSV text on `|` only and requires distinct numeric members.
  Slash values, thread strings, and repeated alternatives such as `M4/M4` fail.
  It also does not select parenthesized printed alternatives. Missing: explicit
  per-part selection on both sides preserving threads, duplicates and order.
- `empty_dash = "Š"` maps the printed glyph to an empty CSV value, not `NONE`.
  A literal sentinel-to-dash mapping is unavailable. These remain findings.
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
  cannot select key y bands independently from value y bands.

The numeric S discrepancy remains a finding, as do all unequal comparisons
listed above. No pass record is manufactured while findings remain.
