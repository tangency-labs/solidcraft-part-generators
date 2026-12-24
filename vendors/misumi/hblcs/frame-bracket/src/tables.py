"""Reader tables, written from data/ (tools/tables). The three designs share one reader, so they get the same tables."""
from .catalogue import ALTERATIONS, NEAR, NOT_MADE, REFUSED, TYPES

DESIGNS = ("hblcs-blind-corner", "hblcs-angle-45", "hblcs-angle-135")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "config", "stem", "material", "surface", "alts", "page"]
    return {
        "types.csv": [columns] + [[str(t[c] or "") for c in columns] for t in TYPES.values()],
        "near.csv": [["key", "meant"]] + [[k, r["meant"]] for k, r in NEAR.items()],
        "not_made.csv": [["key", "full", "why", "page"]] + [[k, r["full"], r["why"], r["page"]] for k, r in NOT_MADE.items()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(TYPES)], ["near", "|".join(NEAR)], ["not_made", "|".join(NOT_MADE)]],
    }
