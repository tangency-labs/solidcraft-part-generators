"""Reader tables generated from independently cited data rows."""
from .catalogue import DATA
from runtime.table import read_csv


def tables(design):
    rows = read_csv(DATA / "sizes.csv")
    columns = list(rows[0])
    return {"sizes.csv": [columns] + [[r[c] for c in columns] for r in rows]}
