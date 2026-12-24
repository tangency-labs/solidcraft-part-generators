"""Reader tables of the design, written from data/ (tools/tables): the types with their listed No., and the SET pairs."""
from .catalogue import SETS, TABLES, TYPES, level_with, uneven


def tables(design):
    if design != "support-unit":
        raise ValueError(design)
    return {
        "types.csv": [["key", "series", "material", "surface", "page", "listed"]]
        + [[k, t["series"], t["material"], t["surface"], t["page"], "|".join(TABLES[t["series"]])] for k, t in TYPES.items()],
        # one line for each SET: the support unit it names, both axis heights, and the support unit of the same height
        "sets.csv": [["key", "support", "level", "fixed_h", "support_h", "near"]]
        + [[k, u, "no" if uneven(k) else "yes", TABLES["fixed"][k]["h"], TABLES["support"][u]["h"], level_with(k)[0]] for k, u in SETS.items()],
    }
