"""Reader tables of the four designs, written from data/ (tools/tables). The designs share one way of reading, so all get the same tables."""
from .catalogue import ALTERATIONS, NEAR, NOT_MADE, PLATE, REFUSED, STRUT, TYPES

DESIGNS = ("hblss-thin-bracket", "hblss-block-bracket", "hblss-strut", "hblss-plate-bracket")


def _range(key, row):
    """The printed range of the number in the code: L of a strut, DC of a plate."""
    if row["kind"] == "strut":
        return [f"{STRUT[key]['l_min']:g}", f"{STRUT[key]['l_max']:g}"]
    if row["kind"] == "plate":
        return [f"{PLATE[key]['dc_min']:g}", f"{PLATE[key]['dc_max']:g}"]
    return ["", ""]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "kind", "stem", "shape", "material", "surface", "alts", "page"]
    numbered = {}
    for row in TYPES.values():
        if row["number"]:
            numbered.setdefault(row["stem"], []).append(row)
    return {
        "types.csv": [columns + ["low", "high"]] + [[t[c] for c in columns] + _range(k, t) for k, t in TYPES.items()],
        "numbers.csv": [["key", "items", "page"]] + [[s, "|".join(r["number"] for r in rows), rows[0]["page"]] for s, rows in numbered.items()],
        "near.csv": [["key", "meant"]] + [[k, r["meant"]] for k, r in NEAR.items()],
        "not_made.csv": [["key", "why"]] + [[k, r["why"]] for k, r in NOT_MADE.items()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "alterations.csv": [["key", "what"]] + [[k, r["what"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["bases", "|".join(TYPES)], ["near", "|".join(NEAR)], ["not_made", "|".join(NOT_MADE)],
                      ["numbered", "|".join(numbered)]],
    }
