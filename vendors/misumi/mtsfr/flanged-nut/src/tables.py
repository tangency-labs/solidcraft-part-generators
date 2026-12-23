"""Reader tables of the design, written from data/ (tools/tables): one row per offered code, the refused types and the size lists."""
from .catalogue import NOT_MODELED, ROUND, ROUND_NEAR, SIZES, TYPES, listed, parse


def tables(design):
    if design != "mtsfr-flanged-nut":
        raise ValueError(design)
    parts = [parse(t + k) for t in TYPES for k in listed(t)]
    others = {t: "|".join(ROUND) if v["reason"] == "no_pilot" else "" for t, v in NOT_MODELED.items()}
    return {
        "types.csv": [["key", "page", "table_sizes"]] + [[t, str(v["page"]), "|".join(SIZES[v["table"]])] for t, v in TYPES.items()],
        "others.csv": [["key", "reason", "near", "page", "table_sizes"]] + [
            [t, v["reason"], v["near"] or "", str(v["page"]), others[t]] for t, v in NOT_MODELED.items()],
        "near.csv": [["key", "near", "page"]] + [[k, v["near"], str(v["page"])] for k, v in ROUND_NEAR.items()],
        "parts.csv": [["key", "row", "thread", "material", "mass", "hand"]] + [
            [p.code, p.configuration, p.thread_size, p.material, f"{p.mass:g} g", p.hand] for p in parts],
        "lists.csv": [["key", "items"]] + [[t, "|".join(listed(t))] for t in TYPES] + [[t, "|".join(listed(t))] for t in others if others[t]],
    }
