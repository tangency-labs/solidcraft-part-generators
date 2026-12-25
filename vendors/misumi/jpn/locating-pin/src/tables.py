"""Reader tables of the large head locating pin design, written from data/ (tools/tables). Sizes in hundredths of a millimeter."""
from .catalogue import CONFIGURABLE, FREE, FREE_ML, LIMITS, SELECTABLE, TABLES, THREADS, TYPES, _h


def _rows(table, numbers):
    return [["key", *numbers]] + [[key, *(str(_h(row[n])) for n in numbers)] for key, row in table.items()]


def tables(design):
    if design != "jpn-locating-pin":
        raise ValueError(design)
    texts = ("kind", "selectable", "diamond", "material", "surface")
    selectable = _rows(SELECTABLE, ("l", "b", "ml", "nose"))
    selectable[0].append("p")
    for line in selectable[1:]:
        line.append(str(SELECTABLE[line[0]]["p"]))
    return {
        "types.csv": [["key", *texts]] + [[k, *(r[t] for t in texts)] for k, r in TYPES.items()],
        "selectable.csv": selectable,
        "configurable.csv": _rows(CONFIGURABLE, ("p_min", "p_max", "l", "b", "ml", "nose", "w")),
        "free.csv": _rows(FREE, ("p_min", "p_max", "p_max_diamond", "l_min", "l_max", "b_min", "b_max", "b_max_diamond", "ml", "nose", "w")),
        "free_ml.csv": _rows(FREE_ML, ("p_min", "p_max", "l_min", "l_max", "b_min", "b_max", "ml_min", "ml_max", "nose", "w")),
        "threads.csv": [["key", "pitch"]] + [[k, str(_h(v))] for k, v in THREADS.items()],
        "limits.csv": [["key", "value"]] + [[k, str(_h(v))] for k, v in LIMITS.items()],
        "series.csv": [["key", "items"]] + [[name, ", ".join(table)] for name, table in TABLES.items()],
    }
