"""Reader tables of the locating pin design, written from data/ (tools/tables)."""
from .catalogue import CONFIGURABLE, FREE, LIMITS, PILOTS, SELECTABLE, TYPES, WRENCH, HOLES, _h


def _rows(table, numbers, texts=()):
    out = [["key", *numbers, *texts]]
    for key, row in table.items():
        out.append([key, *(str(_h(row[n])) for n in numbers), *(str(row[n]) for n in texts)])
    return out


def tables(design):
    if design != "locating-pin":
        raise ValueError(design)
    selectable = _rows(SELECTABLE, ("l", "b", "depth"), ("m",))
    selectable[0].append("p")
    for line in selectable[1:]:
        line.append(str(SELECTABLE[line[0]]["p"]))
    return {
        "types.csv": [["key", "kind", "material", "surface"]] + [[k, r["kind"], r["material"], r["surface"]] for k, r in TYPES.items()],
        "selectable.csv": selectable,
        "configurable.csv": _rows(CONFIGURABLE, ("p_min", "p_max", "l", "b", "depth", "w"), ("m",)),
        "free.csv": _rows(FREE, ("p_min", "p_max", "l_min", "l_max", "l_min_diamond", "b_min", "b_max", "b_max_diamond", "depth", "w"), ("m",)),
        "wrench.csv": _rows(WRENCH, ("p_min", "p_min_diamond", "p_max", "b_min")),
        "holes.csv": [["key", "from", "q"]] + [[str(i), str(_h(k)), str(_h(HOLES[k]))] for i, k in enumerate(sorted(HOLES))],
        "pilots.csv": [["key", "pilot"]] + [[k, str(_h(v))] for k, v in PILOTS.items()],
        "limits.csv": [["key", "value"]] + [[k, str(_h(v))] for k, v in LIMITS.items()],
        "series.csv": [["key", "items"]] + [[n, ", ".join(t)] for n, t in (("selectable", SELECTABLE), ("configurable", CONFIGURABLE), ("free", FREE))],
    }
