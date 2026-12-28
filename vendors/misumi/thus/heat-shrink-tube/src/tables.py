from runtime.table import read_csv
from .catalogue import DATA
"""Reader tables generated from the independent catalog table."""
from .catalogue import SIZES

def tables(design):
    if design != "thus-unshrunk-tube":
        raise ValueError(design)
    cols = list(next(iter(SIZES.values())))
    material = read_csv(DATA / "materials.csv")[0]
    description = [["key", "material", "surface"], [material["key"], material["material"], material["surface"]]]
    return {"materials.csv": description, "sizes.csv": [cols] + [[str(r[k]) for k in cols] for r in SIZES.values()]}
