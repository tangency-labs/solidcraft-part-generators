"""Reader tables of each design, written from data/ (tools/tables)."""
from .catalogue import DESIGNS, FRAMES, ROWS, TYPES, listed


def tables(design):
    types = [t for t, d in DESIGNS.items() if d == design]
    if not types:
        raise ValueError(design)
    rows = [["key", "shape", "material", "page", "offered", "what", "per"]]
    loads = [["key", "load"]]
    for typ in types:
        unit = typ.startswith("BU")
        rows.append([typ, TYPES[typ]["shape"], TYPES[typ]["material"], TYPES[typ]["page"], "|".join(listed(typ)),
                     "overall length" if unit else "No.", "per roller" if unit else ""])
        loads += [[typ + n, FRAMES[typ]["load"] if unit else ROWS[typ + n]["load"]] for n in listed(typ)]
    return {"types.csv": rows, "loads.csv": loads}
