"""Reader tables of the design, written from data/ (tools/tables): the types with their material per size, the threads and the list of sizes."""
from .catalogue import NOT_MODELED, SIZES, THREAD_CLASS, TYPES, material


def tables(design):
    if design != "lock-nut":
        raise ValueError(design)
    return {
        "types.csv": [["key", "page"]] + [[k, str(t["page"])] for k, t in TYPES.items()],
        "set_types.csv": [["key", "nut", "page"]] + [[k, t["nut"], str(t["page"])] for k, t in NOT_MODELED.items()],
        "sizes.csv": [["key", "thread"]] + [[k, f"M{r['M']} x {r['pitch']}, {THREAD_CLASS}"] for k, r in SIZES.items()],
        "parts.csv": [["key", "material", "weight"]] + [
            [t + k, material(t, k), f"{r[kind['weight_column']]} g"] for t, kind in TYPES.items() for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }
