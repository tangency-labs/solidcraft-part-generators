"""Reader tables of the design, written from data/ (tools/tables): the types, the profile of each belt type and the widths."""
from .catalogue import PROFILES, TYPES, WIDTHS, listed_widths


def tables(design):
    if design != "tbo":
        raise ValueError(design)
    types = ["key", "series", "column", "belts", "material", "siblings"]
    profiles = ["key", "pitch", "H", "H_pu", "teeth_min", "teeth_max"]
    widths = ["key", "width_mm", "rubber", "polyurethane", "long"]
    listed = [["key", "codes"]]
    for series, belt in ((r["series"], r["belt"]) for r in PROFILES.values()):
        listed.append([f"{series}-{belt}", "|".join(listed_widths(belt, series))])
    return {
        "types.csv": [types] + [[r[c] for c in types] for r in TYPES.values()],
        "profiles.csv": [profiles] + [[r[c] for c in profiles] for r in PROFILES.values()],
        "widths.csv": [widths] + [[r[c] for c in widths] for r in WIDTHS.values()],
        "listed.csv": listed,
    }
