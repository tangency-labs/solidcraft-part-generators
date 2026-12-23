"""Reader tables of the designs, written from data/ (tools/tables): the stated values per stroke, the offered strokes and forces, the
bracket masses."""
from .catalogue import BRACKETS, STROKES, forces


def tables(design):
    if design.upper() in BRACKETS:
        name = design.upper()
        return {"sizes.csv": [["key", "mass_g"], [name, str(BRACKETS[name]["mass_g"])]]}
    series = design.split("-")[0].upper()
    if series not in STROKES:
        raise ValueError(design)
    columns = ["key", "lmax", "mass_g"] + (["rate_percent"] if series == "HFGSS" else ["forces"])
    out = {"sizes.csv": [columns] + [[str(row[c]) for c in columns] for row in STROKES[series].values()],
           "lists.csv": [["key", "items"], ["strokes", ", ".join(STROKES[series])]]}
    if series == "FRGSS":
        out["forces.csv"] = [["key", "offered"]] + [[f"{s}-{f}", "1"] for s in STROKES[series] for f in forces(s)]
    return out
