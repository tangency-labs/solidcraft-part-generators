"""Reader tables of each design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, FLAT, HOLLOW, PILOT, RANGES, SHAPES, SMKB, TASC, TYPES

FAMILIES = {"smkb-tube": ("smkb", "tasc"), "smkb-hollow-collar": ("hollow",), "smkb-slot-washer": ("flat",),
            "smkb-pilot-washer": ("pilot",), **{f"smkb-kws-{s.lower()}": ("kws",) for s in SHAPES}}


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _rows(data, columns):
    return [["key", *columns]] + [[k, *(_text(r[c]) for c in columns)] for k, r in data.items()]


def tables(design):
    families = FAMILIES[design]
    out = {"types.csv": _rows({k: t for k, t in TYPES.items() if t["family"] in families},
                              ["family", "material", "surface", "column", "page"])}
    lists = [["key", "items"], ["types", "|".join(sorted((k for k, t in TYPES.items() if t["family"] in families), key=len, reverse=True))]]
    for family, data, columns in (("smkb", SMKB, ["D", "d", "lengths"]), ("tasc", TASC, ["d05", "d1"]),
                                  ("hollow", HOLLOW, ["D", "d_sgp", "d_stpg", "d_stpgh", "l_min", "l_max"]),
                                  ("flat", FLAT, ["D", "T", "K", "W", "screw"]), ("pilot", PILOT, ["D", "D1", "T", "K", "W", "screw"])):
        if family in families:
            out[f"{family}.csv"] = _rows(data, columns)
            lists.append([family, "|".join(data)])
    if "pilot" in families:
        lists.append(["flat", "|".join(FLAT)])
    if "kws" in families:
        lists.append(["shapes", "|".join(SHAPES)])
    if "kws" in families or "tasc" in families:
        out["ranges.csv"] = _rows({k: r for k, r in RANGES.items() if k.split("_")[0] in families}, ["lo", "hi", "step"])
    if "kws" in families:
        out["drawing.csv"] = [["key", "value"]] + [[k, _text(DRAWING[k])] for k in ("kws_D_upper", "kws_D_lower", "kws_V_upper", "kws_V_lower")]
    out["lists.csv"] = lists
    return out
