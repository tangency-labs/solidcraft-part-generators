"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes, the tap drills and the printed rules."""
from .catalogue import DATA, TYPES
from runtime.table import read_csv


def _pick(name, columns):
    return [columns] + [[r[c] for c in columns] for r in read_csv(DATA / name)]


def tables(design):
    if design != "hollow-shaft":
        raise ValueError(design)
    return {"types.csv": _pick("types.csv", ["key", "shape", "stainless", "black_chrome", "material", "surface"]),
            "sizes.csv": _pick("sizes.csv", ["key", "l_min", "l_max", "l_max_ss", "m", "m_ss", "d", "d_ss", "l1"]),
            "threads.csv": _pick("threads.csv", ["key", "drill"]),
            "rules.csv": _pick("rules.csv", ["key", "value"]),
            "lists.csv": [["key", "items"], ["D", "|".join(r["key"] for r in read_csv(DATA / "sizes.csv"))],
                          ["starred", "|".join(r["key"] for r in read_csv(DATA / "sizes.csv") if r["d_ss"])]]}
