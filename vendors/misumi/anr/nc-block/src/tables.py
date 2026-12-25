"""Reader table of the design, written from data/ (tools/tables): what the part is called and made of. The sizes are in the recipe's rows."""
from .catalogue import DOWELS, DRAWING, MATERIALS, SELECTION, SERIES, SPECS

PITCH = {"M10": "M10x1.5", "M8": "M8x1.25"}


def _selection(row):
    chosen = row["selection"]
    if chosen not in PITCH:
        return f"diameter {SELECTION[chosen]['diameter']}, through"
    if row["form"] == "through":
        return PITCH[chosen] + ", tapped through"
    return f"{PITCH[chosen]}, thread {SERIES[str(row['series'])]['side_depth']:g} deep"


def tables(design):
    if design != "anr-nc-block":
        raise ValueError(design)
    rows = [["key", "page", "material", "coating", "form", "holes", "size", "selection_hole", "dowel_hole"]]
    for key, row in SPECS.items():
        material, dowel = MATERIALS[row["material"]], DOWELS[row["dowel"]]
        form = "holes through the thickness" if row["form"] == "through" else "side holes"
        size = f"{row['A']} x {DRAWING['long']:g} x {SERIES[str(row['series'])]['thickness']:g} mm"
        rows.append([key, row["page"], material["material"], material["coating"], form, str(row["holes"]), size, _selection(row),
                     f"diameter {dowel['nominal']} F7 (+{dowel['lower']:.3f}/+{dowel['upper']:.3f})"])
    return {"specs.csv": rows}
