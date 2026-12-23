"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import DRAWING, LINK, LINK_SCALED, LINK_TYPES, SET_NOS, SLIDE, SLIDE_SCALED, TYPES


def _rows(columns, rows):
    return [list(columns)] + [[str(row[c]) for c in columns] for row in rows]


def tables(design):
    if design == "link-bar":
        sizes = [{**row, **{k: LINK_SCALED[d][k] for k in ("groove_w", "land_w")}} for d, row in LINK.items()]
        return {
            "sizes.csv": _rows(["key", "F_min", "F_max", "screw", "groove_w", "land_w"], sizes),
            "types.csv": _rows(["key", "material", "surface", "accessories"], [TYPES[t] for t in LINK_TYPES]),
            "drawing.csv": [["key", "value"]] + [[k, str(DRAWING[k])] for k in ("y_min", "y_max", "l_min", "l_max")],
            "lists.csv": [["key", "items"], ["d", "|".join(LINK)], ["set_nos", "|".join(SET_NOS)]],
        }
    if design == "slide-plate":
        sizes = [{**row, "R": SLIDE_SCALED[d]["R"]} for d, row in SLIDE.items()]
        return {
            "sizes.csv": _rows(["key", "D", "R"], sizes),
            "types.csv": _rows(["key", "material", "surface"], [TYPES["SDPT"]]),
            "lists.csv": [["key", "items"], ["d", "|".join(SLIDE)]],
        }
    raise ValueError(design)
