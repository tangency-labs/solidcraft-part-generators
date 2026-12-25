"""Reader tables of the collar design, written from data/ (tools/tables); sizes are whole tenths of a millimeter."""
from .catalogue import BORES, CHAMFERS, DIAMETERS, DRAWING, LENGTHS, LIMITS, SIZES, TYPES, VKC, WALLS


def _t(value):
    return str(int(round(10 * float(value))))


def _tolerance(upper, lower):
    return f"{upper:+g}/{lower:+g} mm".replace("+0/", "0/")


def _grid(rows):
    return "|".join(":".join(_t(r[c]) for c in ("from", "to", "step")) for r in rows.values())


def _bars(values):
    return "|".join(map(str, values)) or "none"


def tables(design):
    if design != "kncl-metal-collar":
        raise ValueError(design)
    columns = ("material", "surface", "hardness")
    types = [["key", "form", "table", *columns, "l_tolerance", "d_max", "wall", "also", "page"]]
    types += [[k, r["form"], r["table"], *(r[c] for c in columns), _tolerance(r["l_upper"], r["l_lower"]), _t(r["d_max"]), r["wall"],
               r["also"], str(r["page"])] for k, r in TYPES.items()]
    configurable, selectable, ranges = {}, {}, {}
    for r in SIZES.values():
        v = str(r["V"])
        configurable.setdefault(v, []).append(r["D"])
        ranges[v] = _t(r["l_min"]), _t(r["l_max"])
        if r["selectable"] == "yes":
            selectable.setdefault(v, []).append(r["D"])
    lists = {"v-selectable": _bars(selectable), "v-configurable": _bars(configurable), "lengths": _bars(LENGTHS),
             "d": _grid(DIAMETERS), "v": _grid(BORES)}
    for rule in ("length", "o1"):
        lists["wall-" + rule] = "|".join(f"{_t(r['to'])}:{_t(r['gap'])}" for r in WALLS.values() if r["rule"] == rule)
    lists["vkc"] = "|".join(f"{_t(r['d_to'])}:{_t(r['gap'])}" for r in VKC.values())
    lists["chamfer"] = "|".join(f"{_t(r['d_to'])}:{k}" for k, r in CHAMFERS.items())
    return {
        "types.csv": types,
        "bores.csv": [["key", "selectable", "configurable", "l_min", "l_max"]] + [
            [v, _bars(selectable.get(v, [])), _bars(outers), *ranges[v]] for v, outers in configurable.items()],
        "lists.csv": [["key", "items"]] + [[k, v] for k, v in lists.items()],
        "limits.csv": [["key", "tenths"]] + [[k, _t(v)] for k, v in LIMITS.items()] + [
            ["v_middle", _t((DRAWING["V_upper"] + DRAWING["V_lower"]) / 2)]],
    }
