"""Reader tables of the design, written from data/ (tools/tables). A letter in front keeps D and AC text, with their one decimal."""
from .catalogue import SIZES, TYPES, example, form


def tables(design):
    if design != "mrs-mini-rod":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "hardness", "surface", "page", "form", "example"]] + [
            [k, r["material"], r["hardness"], r["surface"], r["page"], form(k), example(k)] for k, r in TYPES.items()],
        "sizes.csv": [["key", "l_max", "ac_max"]] + [["d" + k, f"{float(r['l_max']):g}", "AC" + r["ac_max"]] for k, r in SIZES.items()],
    }
