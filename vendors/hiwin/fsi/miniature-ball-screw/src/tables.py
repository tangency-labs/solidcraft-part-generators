"""Reader tables of the design, written from data/ (tools/tables): the data columns the code reader looks up, without their citations."""
from .catalogue import MARKS, NUTS, OFFERS, SCREWS, SIZES, SPELLINGS, pairs


def tables(design):
    if design != "fsi-miniature-ball-screw":
        raise ValueError(design)
    return {
        "sizes.csv": [["key", "lead", "turns", "nut_l", "right_l", "page"]]
        + [[k, str(r["lead"]), r["turns"], str(NUTS[k]["nut_l"]), str(SCREWS[k]["right_l"]), str(r["page"])] for k, r in SIZES.items()],
        "offers.csv": [["key", "l1", "l3", "stroke"]] + [[k, str(r["l1"]), str(r["l3"]), str(r["stroke"])] for k, r in OFFERS.items()],
        "pairs.csv": [["key", "items"]] + [[k, "|".join(pairs(k))] for k in SIZES],
        "spellings.csv": [["key", "model"]] + [[k, r["model"]] for k, r in SPELLINGS.items()],
        "marks.csv": [["key", "name"]] + [[k, r["name"]] for k, r in MARKS.items()],
    }
