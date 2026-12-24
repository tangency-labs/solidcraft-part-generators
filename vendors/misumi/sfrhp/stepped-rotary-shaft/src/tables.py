"""Reader tables of the design, written from data/ (tools/tables): the types, the size tables, the printed limits of D and P for every whole
diameter, the length tolerances, the cuts of the alterations, the values of the drawing and the types that offer a D another type lacks."""
from .catalogue import ALTERATIONS, DRAWING, FLATS, GROOVES, LENGTHS, SIZES, TYPES, fit, listed, others


def _limits(value, name):
    _, upper, lower = fit(value, name)
    return f"{name} {upper:g}/{lower:g} mm"


def tables(design):
    if design != "sfrhp-shaft":
        raise ValueError(design)
    columns = ["key", "size_table", "d_class", "p_class", "material", "surface", "D_list"]
    sizes = ["key", "l_min", "l_max", "p_min", "y_max"]
    diameters = sorted({r["D"] for r in SIZES.values()})
    near = [[f"{t}-{d}", "|".join(others(t, str(d)))] for t in TYPES for d in diameters if str(d) not in listed(t) and others(t, str(d))]
    smallest = min(r["p_min"] for r in SIZES.values())
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values()],
        "sizes.csv": [sizes] + [[str(r[c]) for c in sizes] for r in SIZES.values()],
        "near.csv": [["key", "types"]] + near,
        "limits.csv": [["key", "h9", "h7", "g6"]] + [[str(v), *(_limits(v, c) for c in ("h9", "h7", "g6"))]
                                                     for v in range(smallest, max(diameters) + 1)],
        "lengths.csv": [["key", "over", "up_to", "tolerance"]] + [
            [k, str(r["over"]), str(r["up_to"]), f"+/-{r['tolerance']:g} mm"] for k, r in LENGTHS.items()],
        "flats.csv": [["key", "l2"]] + [[k, str(r["l2"])] for k, r in FLATS.items()],
        "grooves.csv": [["key", "l1"]] + [[k, str(r["l1"])] for k, r in GROOVES.items()],
        "alterations.csv": [["key", "modeled", "reason"]] + [[k, str(r["modeled"]), r["reason"]] for k, r in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["alterations", "|".join(ALTERATIONS)], ["lengths", "|".join(LENGTHS)]],
        "drawing.csv": [["key", "value"]] + [[k, f"{v:g}"] for k, v in DRAWING.items()],
    }
