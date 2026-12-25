"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import REFUSED, SPECS


def tables(design):
    if design != "ach6-slotted-shim":
        raise ValueError(design)
    return {"specs.csv": [["key", "page", "thickness", "finish"]] + [[k, r["page"], f"{r['A']:.2f} mm", r["finish"]] for k, r in SPECS.items()],
            "refused.csv": [["key", "reason", "page"]] + [[k, r["reason"], r["page"]] for k, r in REFUSED.items()]}
