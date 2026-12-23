"""Reader tables of the designs, written from data/ (tools/tables)."""
from .catalogue import AXIS, BRACKETS, LIMITS, NUTS, SIZES, TYPES

SCREWS = {"straight": "MSSR", "one-end-stepped": "MSSRA", "both-ends-stepped": "MSSRW", "nut": "MSSRN"}


def tables(design):
    if design == "nut-bracket":
        return {"bracket.csv": [["key"]] + [[k] for k in BRACKETS],
                "lists.csv": [["key", "items"], ["sizes", "|".join(BRACKETS)]]}
    typ = SCREWS[design]
    out = {
        "sizes.csv": [["key", "d", "lead", "starts", "l_min", "l_max", "vq", "nut_a"]] + [
            [k, r["d"], r["lead"], r["starts"], r["l_min"], r["l_max"], r["vq"], f"{NUTS[r['d']]['A']:g}"] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }
    if typ in ("MSSRA", "MSSRW"):
        out["limits.csv"] = [["key", "largest", "below"]] + [
            [f"{size}-{v}", f"{largest:g}", "" if below is None else f"{below:g}"] for (size, v), (largest, below) in LIMITS.items()]
    return out
