"""Reader tables of the design, written from data/ (tools/tables): one row per offered code, the refused types and the size lists."""
from .catalogue import NOT_MODELED, SIZES, TYPES, listed, parse


def tables(design):
    if design != "lead-screw-nut":
        raise ValueError(design)
    parts = [parse(t + k) for t in TYPES for k in listed(t)]
    return {
        "types.csv": [["key", "page", "table_sizes"]] + [[t, str(v["page"]), "|".join(SIZES[v["table"]])] for t, v in TYPES.items()],
        "others.csv": [["key", "reason", "near", "page"]] + [[t, v["reason"], v["near"] or "", str(v["page"])] for t, v in NOT_MODELED.items()],
        "parts.csv": [["key", "row", "thread", "material", "mass", "hand"]] + [
            [p.code, p.configuration, p.thread_size, p.material, f"{p.mass:g} g", p.hand] for p in parts],
        "lists.csv": [["key", "items"]] + [[t, "|".join(listed(t))] for t in TYPES],
    }
