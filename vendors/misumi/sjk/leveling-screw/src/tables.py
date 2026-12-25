"""Reader tables of the five designs, written from data/ (tools/tables): the types and sizes of the design, as they are written there."""
from runtime.table import read_csv

from .catalogue import DATA, FILES, JACK, NUT


def _rows(name, without=("source", "page", "status"), keep=lambda row: True):
    rows = read_csv(DATA / name)
    columns = [c for c in rows[0] if c not in without]
    return [columns] + [[r[c] for c in columns] for r in rows if keep(r)]


def tables(design):
    if design not in FILES:
        raise ValueError(design)
    out = {"types.csv": _rows("types.csv", ("design", "source", "status"), lambda r: r["design"] == design), "sizes.csv": _rows(FILES[design])}
    if design == JACK:
        out["strokes.csv"] = _rows("strokes.csv")
        out["threads.csv"] = [["key", "B"]] + [[r["M"], r["B"]] for r in read_csv(DATA / "jack.csv")]
    if design == NUT:
        out["misprints.csv"] = _rows("misprints.csv")
    return out
