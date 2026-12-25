"""Reader tables of the five designs, written from data/ (tools/tables): the types, sizes and lengths of the design, as they are written there."""
from runtime.table import read_csv

from .catalogue import DATA, FILES, TYPES


def _rows(name, without=("source", "page", "status"), keep=lambda row: True):
    rows = read_csv(DATA / name)
    columns = [c for c in rows[0] if c not in without]
    return [columns] + [[r[c] for c in columns] for r in rows if keep(r)]


def tables(design):
    if design not in FILES:
        raise ValueError(design)
    lists = {t["list"] for t in TYPES.values() if t["design"] == design}
    return {"types.csv": _rows("types.csv", ("design", "source", "status"), lambda r: r["design"] == design), "sizes.csv": _rows(FILES[design]),
            "lengths.csv": _rows("lengths.csv", keep=lambda r: r["key"].split("-")[0] in lists)}
