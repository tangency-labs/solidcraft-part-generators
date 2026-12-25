"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import BANDS, SIZES, TYPES, example, form

COPIED = ("kind", "adhesive", "material", "hardness", "color", "page")


def tables(design):
    if design != "wrbn-rubber-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", *COPIED, "sizes", "form", "example"]] + [
            [k, *(r[c] for c in COPIED), "|".join(SIZES) if r["kind"] == "selectable" else "", form(k), example(k)] for k, r in TYPES.items()],
        "sizes.csv": [["key", "V", "T"]] + [[k, r["V"], r["T"]] for k, r in SIZES.items()],
        "bands.csv": [["key", "v_min", "v_max"]] + [[k, r["v_min"], r["v_max"]] for k, r in BANDS.items()],
    }
