"""Reader tables of the designs, written from data/ (tools/tables): the rows each code reader looks up."""
from .catalogue import TABLES, TYPES

DESIGNS = {"jjppn-pin": "jjppn", "pjtp-plunger": "pjtp", "pjlh-plunger": "pjlh", "pjr-plunger": "pjr"}


def number(value):
    return "%g" % value if isinstance(value, float) else value


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    family = DESIGNS[design]
    rows = [["key", "tip"] if family == "jjppn" else ["key"]]
    for key, row in TABLES[family].items():
        rows.append([key, number(row["tip_d"])] if family == "jjppn" else [key])
    types = [["key", "load", "pin_surface"]] + [[k, t["load"], t["pin_surface"]] for k, t in TYPES.items() if t["family"] == family]
    return {"sizes.csv": rows, "types.csv": types}
