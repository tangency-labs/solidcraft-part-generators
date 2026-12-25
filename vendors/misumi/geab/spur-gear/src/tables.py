"""Reader tables of the design, written from data/ (tools/tables): the sizes, the types, the tap drills and the drawing labels."""
from .catalogue import DRAWING, OFFERED, SIZES, THREADS, TYPES

COLUMNS = {"sizes.csv": (SIZES, ["key", "H", "L", "l2", "M", "d", "D", "G", "widths", "shapes", "default_shape", "bore_min", "bore_max",
                                 "bore_635", "brass", "page"]),
           "types.csv": (TYPES, ["key", "family", "material", "surface", "is_brass", "steel_type", "straight_type", "set_screw"]),
           "threads.csv": (THREADS, ["key", "pilot"])}


def _text(value):
    if value is None:
        return ""
    return f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "geab-spur-gear":
        raise ValueError(design)
    out = {name: [columns] + [[_text(row[c]) for c in columns] for row in data.values()] for name, (data, columns) in COLUMNS.items()}
    out["drawing.csv"] = [["key", "value"]] + [[k, _text(v)] for k, v in DRAWING.items()]
    out["lists.csv"] = [["key", "items"], ["offered", OFFERED]]
    return out
