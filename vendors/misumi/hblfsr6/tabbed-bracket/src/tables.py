"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import ALTERATIONS, BASES, NOT_MADE, TYPES


def tables(design):
    if design not in {t["design"] for t in TYPES.values()}:
        raise ValueError(design)
    columns = ["key", "size_row", "material", "surface", "alts", "page"]
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values()],
        "not_made.csv": [["key", "why", "page"]] + [[k, r["why"], r["page"]] for k, r in NOT_MADE.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(BASES)], ["not_made", "|".join(NOT_MADE)]],
    }
