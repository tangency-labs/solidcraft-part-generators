"""Design tables generated only from cited data/."""
import csv
from .catalogue import DATA

def tables(design):
    if design != "sfmkr-shaft": raise ValueError(design)
    result = {}
    for name in ("sizes", "types", "rules", "refusals"):
        p = DATA / (name + ".csv")
        if p.exists():
            with p.open(newline="") as f: result[p.name] = list(csv.reader(f))
        else: result[p.name] = [["key", "reason", "source", "page", "status"]]
    return result
