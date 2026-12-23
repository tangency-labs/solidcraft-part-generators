"""Reader tables of the two designs, written from data/ (tools/tables): the types with the sizes offered in each, and the threads as printed."""
from .catalogue import NOT_MODELED, SIZES, TYPES, offered


def tables(design):
    form = {"square-nut": "square", "hexagon-nut": "hexagon"}[design]
    mine = {k: t for k, t in TYPES.items() if t["form"] == form}
    columns = ["key", "thread", "pair", "material", "hardness", "surface", "set_screw"]
    screw = "m" if form == "square" else "M1"
    out = {
        "types.csv": [columns + ["sizes"]] + [[str(t[c]) for c in columns] + ["|".join(offered(k))] for k, t in mine.items()],
        "sizes.csv": [["key", "coarse", "fine", "screw"]] + [
            [k, r["coarse"] or "none", r["fine"] or "none", r[screw]] for k, r in SIZES[form].items()],
    }
    if form == "hexagon":
        out["other_types.csv"] = [["key", "name"]] + [[k, t["name"]] for k, t in NOT_MODELED.items()]
        out["lists.csv"] = [["key", "items"], ["types", "|".join(TYPES)]]
    return out
