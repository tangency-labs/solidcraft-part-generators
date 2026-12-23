"""Reader tables of both designs, written from data/ (tools/tables). Both designs share one reader, so both get the same tables."""
from .catalogue import ALTERATIONS, NEAR, NOT_MADE, REFUSED, TYPES


def tables(design):
    if design not in ("flange-bracket", "triangle-bracket"):
        raise ValueError(design)
    columns = ["key", "stem", "material", "surface", "alts", "page"]
    return {
        "types.csv": [columns] + [[str(t[c] or "") for c in columns] for t in TYPES.values()],
        "near.csv": [["key", "meant"]] + [[k, r["meant"]] for k, r in NEAR.items()],
        "not_made.csv": [["key", "page"]] + [[k, r["page"]] for k, r in NOT_MADE.items()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(TYPES)], ["near", "|".join(NEAR)], ["not_made", "|".join(NOT_MADE)]],
    }
