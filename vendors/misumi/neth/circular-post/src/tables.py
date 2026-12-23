"""Reader tables of each design, written from data/ (tools/tables): its types and the printed size rows they are ordered from."""
from .catalogue import NOT_OFFERED, PSIZES, SIZES, TYPES

SIZE_COLUMNS = ("l_min", "l_max", "l_step", "f_min", "f_max", "sc_max", "m", "w", "l1", "a")


def tables(design):
    kinds = {"tapped-post": "H", "stud-post": "LP"}
    if design not in kinds:
        raise ValueError(design)
    types = [t for t, r in TYPES.items() if r["kind"] in kinds[design]]
    columns = ("kind", "flats", "material", "surface", "large", "page")
    out = {"types.csv": [["key", *columns]] + [[t, *(TYPES[t][c] for c in columns)] for t in types]}
    out["sizes.csv"] = [["key", *SIZE_COLUMNS, "n"]] + [[k, *(r[c] for c in (*SIZE_COLUMNS, "n"))] for k, r in SIZES.items()]
    if design == "stud-post":
        out["psizes.csv"] = [["key", *SIZE_COLUMNS, "g_min", "g_max"]] + [
            [k, *(r[c] for c in (*SIZE_COLUMNS, "g_min", "g_max"))] for k, r in PSIZES.items()]
        out["absent.csv"] = [["key", "with_flats"]] + [[t, t + "S"] for t in NOT_OFFERED]
    out["lists.csv"] = [["key", "items"], ["D", "|".join(SIZES)]]
    return out
