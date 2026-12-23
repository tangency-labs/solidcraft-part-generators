"""Reader tables of the design, written from data/ (tools/tables): the columns the code reader looks up, without their citations."""
from .catalogue import SIZES, TYPES, listed


def tables(design):
    if design != "wfspring-coil":
        raise ValueError(design)
    columns = "D L d solid mark".split()
    lists = [["key", "items"]]
    for typ in TYPES:
        diameters = listed(typ, "D")
        lists.append([typ, "|".join(map(str, diameters))])
        lists += [[f"{typ}-{d}", "|".join(map(str, listed(typ, "L", D=d)))] for d in diameters]
    return {
        "sizes.csv": [["key", *columns]] + [[k] + [str(r[c]) for c in columns] for k, r in SIZES.items()],
        "types.csv": [["key", "material", "star", "size_page"]] + [[k, r["material"], r["star"], str(r["size_page"])] for k, r in TYPES.items()],
        "lists.csv": lists,
    }
