"""Reader tables of the design, written from data/ (tools/tables). Empty number cells are written as 0."""
from .catalogue import ALTERATIONS, CONFIGURABLE, DRAWING, MODULES, SECTIONS, STANDARD, THREADS, TYPES


def _rows(table, columns, numbers=()):
    out = [["key", *columns]]
    for key, row in table.items():
        out.append([key] + [(row[c].lstrip("M") if c == "M" else row[c]) or ("0" if c in numbers else "") for c in columns])
    return out


def tables(design):
    if design != "rack":
        raise ValueError(design)
    lists = [["key", "items"], ["modules", "|".join(MODULES)]]
    for typ in TYPES:
        source = STANDARD if TYPES[typ]["form"] in ("std", "economy") else CONFIGURABLE
        modules = list(dict.fromkeys(r["module"] for r in source.values() if r["type"] == typ))
        lists.append([typ, "|".join(modules)])
        for module in modules if source is STANDARD else []:
            lists.append([typ + module, "|".join(r["nominal"] for r in source.values() if r["type"] == typ and r["module"] == module)])
    return {
        "types.csv": _rows(TYPES, ["form", "material", "surface", "page"]),
        "sections.csv": _rows(SECTIONS, ["W", "H", "h"], ("W", "H", "h")),
        "standard.csv": _rows(STANDARD, ["section", "holes", "L", "B", "M", "d1", "d2", "Z1", "K"], ("L", "B", "M", "d1", "d2", "Z1", "K")),
        "configurable.csv": _rows(CONFIGURABLE, ["section", "holes", "l_min", "l_max", "M", "d1", "d2", "Z1", "k_min", "k_max"],
                                  ("l_min", "l_max", "M", "d1", "d2", "Z1", "k_min", "k_max")),
        "threads.csv": _rows(THREADS, ["tap_drill"], ("tap_drill",)),
        "alterations.csv": [["key", "sizes"]] + [[k, r["M"]] for k, r in ALTERATIONS.items()],
        "drawing.csv": [["key", "value"]] + [[k, f"{v:g}"] for k, v in DRAWING.items() if k not in ("pressure_angle", "dedendum")],
        "lists.csv": lists,
    }
