"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import LEFT_OUT, OFFERED, SIZES, TYPES

COLUMNS = "d B1 B2 D1 D2 D3 E F H1 H2 J K L N T1 T2 W1 W2 X1 X2 PCD M2 d1 depth".split()


def tables(design):
    if design != "motor-joint":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface", "unit_surface", "offered"]]
        + [[k, t["material"], t["surface"], t["unit_surface"], "|".join(OFFERED[k])] for k, t in TYPES.items()],
        "sizes.csv": [["key", *COLUMNS]] + [[k, *(r[c] for c in COLUMNS)] for k, r in SIZES.items() if k not in LEFT_OUT],
    }
