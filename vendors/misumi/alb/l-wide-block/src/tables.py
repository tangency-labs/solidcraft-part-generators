"""Reader tables of the design, written from data/ (tools/tables): what the part is called and made of, and why an inch block is not made."""
from .catalogue import DOWELS, DRAWING, FORMS, MATERIALS, REFUSED, SELECTION, SPECS

HOLES = {"three": "three holes in each leg", "standard": "four holes in each leg, standard", "opposite": "four holes in each leg, opposite"}
TAPPED = {"M10": "M10x1.5, tapped through", "M8": "M8x1.25, tapped through"}


def _selection(key):
    return TAPPED.get(key) or f"diameter {SELECTION[key]['diameter']}, through"


def _dowel(key):
    row = DOWELS[key]
    lower = f"+{row['lower']:.3f}" if row["lower"] else "0"
    return f"diameter {row['nominal']} {key[1:]} ({lower}/+{row['upper']:.3f})"


def tables(design):
    if design != "alb-l-wide-block":
        raise ValueError(design)
    rows = [["key", "page", "material", "coating", "holes", "size", "base_hole", "upright_hole", "base_dowel", "upright_dowel"]]
    for key, row in SPECS.items():
        material, form = MATERIALS[row["material"]], FORMS[row["form"]]
        size = f"{DRAWING['overall']:g} x {DRAWING['overall']:g} x {form['low_y'] + form['high_y']:g} mm"
        rows.append([key, row["page"], material["material"], material["coating"], HOLES[row["form"]], size, _selection(row["base_hole"]),
                     _selection(row["upright_hole"]), _dowel(row["base_dowel"]), _dowel(row["upright_dowel"])])
    return {"specs.csv": rows, "refused.csv": [["key", "reason", "page"]] + [[k, r["reason"], r["page"]] for k, r in REFUSED.items()]}
