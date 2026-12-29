"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import ENDS, SIZES, TYPES, TAPPED, example, form, offered


def tables(design):
    if design != "piss-pipe":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface", "second", "page", "sizes", "form", "example"]] + [
            [k, r["material"], r["surface"], r["second"], r["page"], "|".join(offered(k)), form(k), example(k)] for k, r in TYPES.items()],
        "sizes.csv": [["key", "offered", "l_min", "l_max"]] + [[k, r["offered"], r["l_min"], r["l_max"]] for k, r in SIZES.items()],
        "ends.csv": [["key", "d_to"]] + [[k, r["d_to"]] for k, r in ENDS.items()],
        "tapped_sizes.csv": [["key", "M", "depth_factor", "offered"]] + [
            [k, r["M"], r["depth_factor"], r["offered"]] for k, r in TAPPED.items()],
    }
