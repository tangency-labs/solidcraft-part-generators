"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import THICK, SIZES, TYPES, example, form

COPIED = ("kind", "adhesive", "material", "hardness", "color", "series", "page")


def tables(design):
    if design != "wsgc-sponge-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", *COPIED, "sizes", "thick", "form", "example"]] + [
            [k, *(r[c] for c in COPIED), "|".join(SIZES) if r["kind"] == "selectable" else "",
             "|".join(t["T"] for t in THICK.values() if t["series"] == r["series"]), form(k), example(k)] for k, r in TYPES.items()],
        "sizes.csv": [["key", "V", "T"]] + [[k, r["V"], r["T"]] for k, r in SIZES.items()],
        "thicknesses.csv": [["key", "d_min", "d_max"]] + [[k, r["d_min"], r["d_max"]] for k, r in THICK.items()],
    }
