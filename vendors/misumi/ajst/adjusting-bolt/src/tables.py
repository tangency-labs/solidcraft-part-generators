"""Reader tables of each design, written from data/ (tools/tables): its types, its sizes with the offered types, and its texts."""
from .catalogue import DESIGNS, SIZES, TYPES, offered, sizes_of

NOTES = {
    "ajst-hex-head": "The neck diameter d and the neck length T are drawn at the middle of their printed limits, D and L at their nominal "
                     "values. The thread is cosmetic. The chamfer of the hexagon, the thread run-out and the cone below a hex socket have "
                     "no printed size and are left out.",
    "ajst-knob": "The neck diameter d and the neck length T are drawn at the middle of their printed limits, D and L at their nominal "
                 "values. The shoulder between the neck and the knob has no printed diameter; it is drawn as wide as the collar, as the figure shows it. "
                 "The thread is cosmetic. The knurl, the thread run-out and the cone below a hex socket have no printed size and are left out.",
}
TYPE_COLUMNS = ["key", "family", "head", "thread", "material", "surface", "page"]


def _thread(row, family, column):
    """The printed "M x Pitch" cell; the AJSTK table prints no pitch, only that the thread is coarse."""
    if family == "AJSTK":
        return f"M{row['key']} coarse" if column == "coarse" else ""
    return f"M{row[column]}" if row.get(column) else ""


def tables(design):
    families = [f for f, d in DESIGNS.items() if d == design]
    if not families:
        raise ValueError(design)
    rows = [(f, m, r) for f in families for m, r in SIZES[f].items()]
    return {
        "types.csv": [TYPE_COLUMNS + ["sizes"]] + [
            [str(r[c]) for c in TYPE_COLUMNS] + ["|".join(sizes_of(t))] for t, r in TYPES.items() if r["family"] in families],
        "sizes.csv": [["key", "l_min", "l_max", "offered", "coarse", "fine"]] + [
            [f"{f}-{m}", str(r["l_min"]), str(r["l_max"]), "|".join(offered(f, m)), _thread(r, f, "coarse"), _thread(r, f, "fine")]
            for f, m, r in rows],
        "texts.csv": [["key", "text"], ["note", NOTES[design]]],
    }
