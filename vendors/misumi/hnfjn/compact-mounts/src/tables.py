"""Reader tables of the three designs, written from data/ (tools/tables)."""
from .catalogue import ANCHOR, DOOR, MOUNTS, TYPES, _text


def _table(rows, columns):
    return [["key", *columns]] + [[k, *(_text(r[c]) for c in columns)] for k, r in rows.items()]


def tables(design):
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    out = {"types.csv": _table(types, ["name", "material", "surface", "reason"])}
    lists = {"sizes": "|".join(DOOR if design == "hnfjn-door-caster" else ANCHOR)}
    if design == "hnfjn-leveling-mount":
        lists = {}
        for row in MOUNTS.values():
            lists.setdefault(_text(row["D"]), []).append(_text(row["M"]))
        lists = {"sizes": "|".join(lists), **{d: "|".join(v) for d, v in lists.items()}}
    out["lists.csv"] = [["key", "items"]] + [[k, v] for k, v in lists.items()]
    if design == "hnfjn-leveling-mount":
        out["mounts.csv"] = _table(MOUNTS, ["D", "M", "pitch", "A", "extrusion", "l1", "l2", "B", "load_kn", "mass_n", "mass_r"])
    elif design == "hnfjn-door-caster":
        out["sizes.csv"] = _table(DOOR, ["B", "d", "extrusion", "load_n", "mass_g", "screw", "nut"])
    elif design == "hnfjn-anchor-foot":
        out["sizes.csv"] = _table(ANCHOR, ["mass_g", "extrusion", "screw"])
    else:
        raise ValueError(design)
    return out
