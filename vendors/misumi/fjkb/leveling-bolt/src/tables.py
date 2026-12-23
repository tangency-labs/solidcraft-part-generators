"""Reader tables of the three designs, written from data/ (tools/tables): the types of the design, its sizes and its lengths."""
from .catalogue import LENGTHS, SIZES, TYPES


def tables(design):
    if design not in SIZES:
        raise ValueError(design)
    columns = ["key", "selectable", "sibling", "fixed_type", "sizes", "material", "hardness", "surface"]
    reverse = {t["sibling"]: t["key"] for t in TYPES.values() if t["sibling"]}
    mine = [t for t in TYPES.values() if t["design"] == design]
    extra = [c for c in ("L",) if all(c in r for r in SIZES[design].values())]
    size_columns = ["pitch", "load_kn", "mass_g", *extra]
    out = {
        "types.csv": [columns] + [[str(dict(t, fixed_type=reverse.get(t["key"]))[c] or "") for c in columns] for t in mine],
        "sizes.csv": [["key", *size_columns]] + [[k, *(str(r[c]) for c in size_columns)] for k, r in SIZES[design].items()],
    }
    names = {t["key"] for t in mine}
    rows = [[k, "|".join(v)] for k, v in LENGTHS.items() if k.rstrip("0123456789") in names]
    out["lengths.csv"] = [["key", "lengths"]] + rows
    return out
