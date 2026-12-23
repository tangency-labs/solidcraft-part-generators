"""Reader tables of the design, written from data/ (tools/tables): the columns the code reader looks up, without their citations."""
from .catalogue import SIZES, TYPES, listed


def tables(design):
    if design != "round-wire-spring":
        raise ValueError(design)
    columns = "D L d solid deflection load ground".split()
    lists = [["key", "items"]]
    for typ in TYPES:
        diameters = listed(typ, "D")
        lists.append([typ, "|".join(map(str, diameters))])
        lists += [[f"{typ}-{d}", "|".join(map(str, listed(typ, "L", D=d)))] for d in diameters]
    return {
        "sizes.csv": [["key", *columns]] + [[k] + [str(r[c]) for c in columns] for k, r in SIZES.items()],
        "types.csv": [["key", "material"]] + [[k, r["material"]] for k, r in TYPES.items()],
        "lists.csv": lists,
    }
