"""Reader tables of the design, written from data/ (tools/tables): the printed designations, their sizes and the series."""
from .catalogue import BEARINGS, SERIES, SIZES, made_in

DESIGNS = ("thrust-ball-bearing",)


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    bearings = [[key, row["key"].replace("/", "-"), name, row["page"]] for key, (name, row) in BEARINGS.items()]
    return {"bearings.csv": [["key", "row", "designation", "page"], *bearings],
            "sizes.csv": [["key", "page", "made", "printed"], *([key, s["page"], s["made"], s["printed"]] for key, s in SIZES.items())],
            "series.csv": [["key", "label", "name", "pages", "made"],
                           *([key, s["label"], s["name"], s["pages"], made_in(key)] for key, s in SERIES.items())]}
