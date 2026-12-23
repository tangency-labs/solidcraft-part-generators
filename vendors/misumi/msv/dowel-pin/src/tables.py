"""Reader tables of each design, written from data/ (tools/tables): its types, sizes with their printed lengths, the sizes listed per
type, the codes left out because the page is unclear, and the sizes whose thread is shallower at L 10."""
from .catalogue import SIZES, TYPES, UNCLEAR, thread_of, tolerance_of


def tables(design):
    types = [t for t, r in TYPES.items() if r["design"] == design]
    if not types:
        raise ValueError(design)
    sizes = [r for r in SIZES.values() if r["type"] in types]
    out = {
        "types.csv": [["key", "material", "hardness", "page"]] + [[t] + [TYPES[t][c] for c in ("material", "hardness", "page")] for t in types],
        "sizes.csv": [["key", "lengths", "tolerance", "thread"]] + [
            [r["key"], r["lengths"], tolerance_of(r), thread_of(r) or "none"] for r in sizes],
        "lists.csv": [["key", "items"]] + [[t, "|".join(r["D"] for r in sizes if r["type"] == t)] for t in types],
        "unclear.csv": [["key", "reason"]] + [[k, r["reason"]] for k, r in UNCLEAR.items() if k.split("-")[0].rstrip("0123456789.") in types],
    }
    if design in ("radius-tapped-pin", "tapped-pin"):
        out["l10.csv"] = [["key", "l"]] + [[r["key"], r["l_at_10"]] for r in sizes if r["l_at_10"]]
    return out
