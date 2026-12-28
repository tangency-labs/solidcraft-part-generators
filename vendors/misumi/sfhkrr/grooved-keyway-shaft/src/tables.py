"""Design tables generated only from cited data/."""
import csv
from .catalogue import DATA, SIZES

def tables(design):
    if design != "sfhkrr-shaft": raise ValueError(design)
    result = {}
    for name in ("sizes", "types", "rules", "refusals"):
        p = DATA / (name + ".csv")
        if p.exists():
            with p.open(newline="") as f: result[p.name] = list(csv.reader(f))
        else: result[p.name] = [["key", "reason", "source", "page", "status"]]
    columns = [k for k in result["sizes.csv"][0] if k not in ("source","page","status")]
    columns += ["groove_d","groove_lower","groove_upper","groove_m","groove_upper_m","source","page","status"]
    result["sizes.csv"] = [columns] + [[SIZES[key][k] for k in columns] for key in SIZES]
    return result
