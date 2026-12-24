"""Reader tables of the three designs, written from data/ (tools/tables). L, E and R are in tenths of a millimeter; D of the L selectable
and L configurable types also, D of the tolerance types and D_max of the nose radii in hundredths."""
from .catalogue import CHAMFERS, DRAWING, LIMITS, NOSES, RANGES, SELECTABLE, TYPES, scaled

TIPS = {"sfst-flat": ("flat", "tapered"), "sfst-sphere": ("sphere",), "sfst-taper-r": ("taper-r",)}


def tables(design):
    places = lambda group: 2 if group == "tolerance" else 1
    out = {
        "types.csv": [["key", "tip", "group", "D_min", "material", "hardness"]] + [
            [k, t["tip"], t["group"], str(scaled(t["D_min"], places(t["group"]))), t["material"], t["hardness"]]
            for k, t in TYPES.items() if t["tip"] in TIPS[design]],
        "ranges.csv": [["key", "D_max", "L_min", "L_max", "L_step", "E_min", "E_max", "E_step"]] + [
            [k, str(scaled(r["D_max"], places(k))), *(str(scaled(r[c], 1)) for c in ("L_min", "L_max", "L_step", "E_min", "E_max", "E_step"))]
            for k, r in RANGES.items()],
        "limits.csv": [["key", "text"]] + [[k, f"{r['lower']:+.3f} to {r['upper']:+.3f} mm"] for k, r in LIMITS.items()],
    }
    if design == "sfst-taper-r":
        out["noses.csv"] = [["key", "R", "D_max"]] + [[k, str(scaled(r["R"], 1)), str(scaled(r["D_max"], 2))] for k, r in NOSES.items()]
        return out
    out["selectable.csv"] = [["key", "lengths", "E"]] + [[k, ", ".join(map(str, r["L"])), str(scaled(r["E"], 1))] for k, r in SELECTABLE.items()]
    out["lists.csv"] = [["key", "items"], ["D", ", ".join(SELECTABLE)]]
    if design == "sfst-flat":
        out["chamfers.csv"] = [["key", "C"], ["C0.1", str(CHAMFERS["C0.1"])]]
        out["drawing.csv"] = [["key", "value"], ["tan", str(DRAWING["tan"])]]
    return out
