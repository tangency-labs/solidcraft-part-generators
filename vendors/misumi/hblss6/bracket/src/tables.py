"""Reader tables, written from data/ (tools/tables). The three designs share one reader, so all get the same tables."""
from .catalogue import ALTERATIONS, DESIGNS, NOT_OFFERED, REFUSED, TYPES


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "stem", "material", "surface", "alts", "shapes", "page"]
    return {
        "types.csv": [columns] + [[str(t[c] or "") for c in columns] for t in TYPES.values()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "not_offered.csv": [["key", "why"]] + [[k, r["why"]] for k, r in NOT_OFFERED.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(TYPES)], ["not_offered", "|".join(NOT_OFFERED)]],
    }
