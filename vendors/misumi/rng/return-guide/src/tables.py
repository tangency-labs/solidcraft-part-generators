"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES


def tables(design):
    if design != "rng-guide":
        raise ValueError(design)
    return {"lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
            "threads.csv": [["key", "thread"]] + [[k, f"M{r['M']}"] for k, r in SIZES.items()]}
