"""Reader tables of the washer design, written from data/ (tools/tables)."""
from .catalogue import BORES, DIAMETERS, GAPS, KEYWAY, LIMITS, TYPES, WALLS


def _t(value):
    return str(int(round(10 * float(value))))


def tables(design):
    if design != "metal-washer":
        raise ValueError(design)
    types = [["key", "material", "surface", "d_max", "wall", "t_min"]]
    types += [[k, r["material"], r["surface"], _t(r["d_max"]), r["wall"], _t(r["t_min"])] for k, r in TYPES.items()]
    lists = {
        "d": "|".join(":".join(_t(r[c]) for c in ("from", "to", "step", "t_min", "t_max")) for r in DIAMETERS.values()),
        "v": "|".join(":".join(_t(r[c]) for c in ("from", "to", "step")) for r in BORES.values()),
        "gap": "|".join(f"{_t(k)}:{_t(r['gap'])}" for k, r in GAPS.items()),
        "keyway": "|".join(":".join(_t(r[c]) for c in ("v_to", "b", "t", "gap")) for r in KEYWAY.values()),
    }
    for name in ("std", "al"):
        lists["wall-" + name] = "|".join(f"{_t(r['d_to'])}:{_t(r['less'])}" for r in WALLS.values() if r["wall"] == name)
    return {
        "types.csv": types,
        "lists.csv": [["key", "items"]] + [[k, v] for k, v in lists.items()],
        "limits.csv": [["key", "tenths"]] + [[k, _t(v)] for k, v in LIMITS.items()],
    }
