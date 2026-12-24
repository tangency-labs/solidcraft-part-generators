"""Reader tables of the flat head locating pin design, written from data/ (tools/tables). Sizes in hundredths of a millimeter."""
from .catalogue import CONFIGURABLE, FITS, FREE, LIMITS, PILOTS, SELECTABLE, TABLES, TAPS, TYPES, _h


def _rows(table, numbers):
    return [["key", *numbers]] + [[key, *(str(_h(row[n])) for n in numbers)] for key, row in table.items()]


def tables(design):
    if design != "jpflat-locating-pin":
        raise ValueError(design)
    texts = ("kind", "no_d", "material", "surface")
    selectable = _rows(SELECTABLE, ("l", "b", "c"))
    selectable[0].append("p")
    for line in selectable[1:]:
        line.append(str(SELECTABLE[line[0]]["p"]))
    return {
        "types.csv": [["key", *texts]] + [[k, *(r[t] for t in texts)] for k, r in TYPES.items()],
        "fits.csv": [["key", "form", "fit"]] + [[k, r["form"], r["fit"]] for k, r in FITS.items()],
        "selectable.csv": selectable,
        "configurable.csv": _rows(CONFIGURABLE, ("p_min", "p_max", "l", "b", "c")),
        "free.csv": _rows(FREE, ("p_min", "p_max", "l_min", "l_max", "b_min", "b_max", "c")),
        "taps.csv": [["key", "m", "depth"]] + [[k, r["m"], str(_h(r["depth"]))] for k, r in TAPS.items()],
        "pilots.csv": [["key", "pilot"]] + [[k, str(_h(v))] for k, v in PILOTS.items()],
        "limits.csv": [["key", "value"]] + [[k, str(_h(v))] for k, v in LIMITS.items()],
        "series.csv": [["key", "items"]] + [[name, ", ".join(table)] for name, table in {**TABLES, "taps": TAPS}.items()],
    }
