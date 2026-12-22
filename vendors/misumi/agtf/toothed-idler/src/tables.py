"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with what the part text states, and the codes of each pitch."""
from .catalogue import SIZES, TYPES, listed


def tables(design):
    if design != "toothed-idler":
        raise ValueError(design)
    type_columns = ["key", "table", "column", "material", "flange_material", "bearing_material", "surface"]
    size_columns = ["key", "teeth", "belt", "d", "pd", "od", "steel", "page"]
    return {
        "types.csv": [type_columns] + [[str(t[c]) for c in type_columns] for t in TYPES.values()],
        "sizes.csv": [size_columns + ["bearings"]] + [
            [str(r[c]) for c in size_columns] + [f"{r['bearing']}ZZ x {int(r['n'])}"] for r in SIZES.values()],
        "lists.csv": [["key", "items"]] + [[f"{t}-{p}", "|".join(listed(t, p)) + "|"] for t in TYPES for p in "235" if listed(t, p)],
    }
