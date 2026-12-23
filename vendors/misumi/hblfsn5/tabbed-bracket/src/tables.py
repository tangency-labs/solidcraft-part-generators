"""Reader tables of the three designs, written from data/ (tools/tables). The designs share one reader, so all get the same tables."""
from .catalogue import ALTERATIONS, BASES, NEAR, NOT_MADE, TYPES


def tables(design):
    if design not in {t["design"] for t in TYPES.values()}:
        raise ValueError(design)
    columns = ["key", "size_row", "stem", "material", "surface", "alts", "taps", "page"]
    return {
        "types.csv": [columns] + [[str(t[c] or "") for c in columns] for t in TYPES.values()],
        "near.csv": [["key", "meant"]] + [[k, r["meant"]] for k, r in NEAR.items()],
        "not_made.csv": [["key", "why", "page"]] + [[k, r["why"], r["page"]] for k, r in NOT_MADE.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(BASES)], ["not_made", "|".join(NOT_MADE)]],
    }
