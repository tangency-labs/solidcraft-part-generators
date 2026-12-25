"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES


def tables(design):
    if design != "ws-shaft":
        raise ValueError(design)
    return {"lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
            "threads.csv": [["key", "left", "right"]] + [[k, f"M{r['M2']} x {r['P2']}", f"M{r['M1']} x {r['P1']}"] for k, r in SIZES.items()]}
