"""Reader tables, written from data/ (tools/tables): the series, and for each series its page and diameters D."""
from .catalogue import ROWS, SERIES, SIZES, heads, note


def tables(design):
    if design != "jiglx-centering-tool":
        raise ValueError(design)
    return {"lists.csv": [["key", "items", "note"], ["series", "|".join(SERIES), ""]] + [[f"s{s}", "|".join(heads(s)), note(s)] for s in SERIES],
            "adapters.csv": [["key", "adapters"]] + [[key, ROWS[key]["adapters"]] for key in SIZES]}
