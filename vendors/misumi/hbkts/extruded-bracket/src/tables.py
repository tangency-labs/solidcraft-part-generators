"""Reader tables of both designs, written from data/ (tools/tables). Both designs share one reader, so both get the same tables."""
from .catalogue import ALTERATIONS, BASES, NEAR, REFUSED, TYPES


def tables(design):
    if design not in ("hbkts-thick", "hbkts-ultra"):
        raise ValueError(design)
    columns = ["key", "stem", "material", "surface", "alts", "page"]
    return {
        "types.csv": [columns] + [[str(t[c] or "") if c != "page" else str(int(float(t[c]))) for c in columns] for t in TYPES.values()],
        "near.csv": [["key", "meant"]] + [[k, r["meant"]] for k, r in NEAR.items()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(BASES)], ["near", "|".join(NEAR)]],
    }
