"""Reader tables of each design, written from data/ (tools/tables): its types, and per type and M what the reader needs."""
from .catalogue import FORMS, TABLES, TYPES, sizes_of


def tables(design):
    types = [t for t in TYPES.values() if t["design"] == design]
    if not types:
        raise ValueError(design)
    sizes = [["key", "row", "thread", "H", "L_min", "L_max", "D", "T_list"]]
    lists = [["key", "items", "form"]]
    for t in types:
        typ = t["key"]
        lists.append([typ, "|".join(sizes_of(typ)), FORMS.get(t["table"], "<M>")])
        for M in sizes_of(typ):
            row = TABLES[t["table"]][M]
            thread = f"M{M}x{float(row['fine_pitch']):g}" if t["variant"] == "fine" else "M" + M
            sizes.append([typ + M, M + t["row_suffix"], thread, str(row.get("H", "")) if t["table"] == "tall" else "",
                          str(row.get("L_min", "")), str(row.get("L_max", "")),
                          str(row["D"]) if t["table"] == "knurled" else "", str(row.get("T_list", ""))])
    columns = ["key", "material", "surface", "hardness", "note", "page"]
    return {"types.csv": [columns] + [[str(t[c]) for c in columns] for t in types], "sizes.csv": sizes, "lists.csv": lists}
