"""Reader tables of the design, written from data/ (tools/tables): the types, the length of the types
sold in one length, the length range of the others, the colors, and what is refused with its reason."""
from .catalogue import COLORS, REFUSED, TYPES, example


def tables(design):
    if design != "hsca-cover":
        raise ValueError(design)
    columns = ["key", "name", "figure", "form", "sizes", "size_845", "colors", "set", "code_length", "sibling",
               "material", "surface", "page"]
    first = {t: example(t, "").split("-", 1)[1] for t in TYPES}
    return {
        "types.csv": [columns + ["example"]] + [[t[c] for c in columns] + [first[k]] for k, t in TYPES.items()],
        "pieces.csv": [["key", "length_mm"]] + [[k, t["length_mm"]] for k, t in TYPES.items() if t["length_mm"]],
        "ranges.csv": [["key", "l_min", "l_max"]] + [[k, t["l_min"], t["l_max"]] for k, t in TYPES.items() if t["l_min"]],
        "colors.csv": [["key", "name", "material"]] + [[k, c["name"], c["material"]] for k, c in COLORS.items()],
        "not_modeled.csv": [["key", "kind", "why", "page"]] + [[k, r["kind"], r["why"], r["page"]] for k, r in REFUSED.items()],
    }
