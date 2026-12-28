from runtime.table import read_csv
from .catalogue import DATA
"""Reader lookup tables, derived only from the catalog size table."""
from .catalogue import SIZES

def tables(design):
    columns = list(next(iter(SIZES.values())))
    material = read_csv(DATA / "materials.csv")[0]
    description = [["key", "material", "surface"], [material["key"], material["material"], material["surface"]]]
    return {"materials.csv": description, "sizes.csv": [columns] + [[str(r[k]) for k in columns] for r in SIZES.values()],
            "lists.csv": [["key","items"],["sizes","|".join(SIZES)]]}
