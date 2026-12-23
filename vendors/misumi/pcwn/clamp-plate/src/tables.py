"""Reader tables of the designs, written from data/ (tools/tables): the types, the listed lengths per size, the shim materials and the
printed masses."""
from .catalogue import FAMILIES, MASSES, SIZES, THICKNESS, TYPES, thicknesses


def tables(design):
    if design not in FAMILIES:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    columns = ["key", "name", "material", "surface", "pad_material", "sizes"]
    offered = {s for t in types.values() for s in t["sizes"].split("|")}
    out = {"types.csv": [columns + ["thicknesses"]] + [[t[c] for c in columns] + ["|".join(thicknesses(k)) or "none"] for k, t in types.items()],
           "sizes.csv": [["key", "lengths"]] + [[k, r["lengths"]] for k, r in SIZES[design].items() if k in offered],
           "lists.csv": [["key", "items"], ["types", "|".join(types)]]}
    if design == "pcwn-shim":
        out["thickness.csv"] = [["key", "material"]] + [[k, r["material"]] for k, r in THICKNESS.items()]
    if design == "pcwn-wide-thrust-screw":      # the standard type in the sizes these types do not have
        out["standard.csv"] = [["key", "lengths"]] + [[k, r["lengths"]] for k, r in SIZES[design].items() if k not in offered]
    masses = [[k, r["mass_g"]] for k, r in MASSES.items() if k.rstrip("0123456789-") in types]
    if masses:
        out["masses.csv"] = [["key", "mass_g"]] + masses
    return out
