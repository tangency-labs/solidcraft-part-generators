"""Reader tables of each design, written from data/ (tools/tables): its types, the sizes with every printed range, and the L of each type."""
from .catalogue import LENGTHS, NOT_AVAILABLE, SIZES, SOCKET, TYPES, design_of, f_range, lengths, near_types, offered_sizes, pitches, thread_sizes

DESIGNS = (SOCKET, "gmsb-knurled-head")


def _limits(row, tol):
    return f"{row[tol + '_upper']}/{row[tol + '_lower']} mm" if row[tol + "_upper"] else ""


def _size(key, row):
    ranged = bool(row["l_min"])
    low, high = f_range(row["family"], row["D"]) if ranged else ("", "")
    threads = "|".join(thread_sizes(row["D"])) if row["family"] == "GDMSB" else row["M"]
    return [key, row["E"], row["F"], threads, row["l_min"], row["l_max"], str(low), str(high), row["lf_max"],
            _limits(row, "e9"), _limits(row, "g6"), _limits(row, "h7")]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if design_of(k) == design}
    families = {t["family"] for t in types.values()}
    columns = ["family", "tolerance", "material", "hardness", "strength_class", "surface", "identification", "page"]
    listed = []
    for typ, kind in types.items():
        for row in LENGTHS.values():
            if row["table"] == kind["length_table"]:
                printed = "no" if f"{typ}-{row['D']}" in NOT_AVAILABLE else "yes"
                listed.append([f"{typ}-{row['D']}", printed, "|".join(lengths(typ, row["D"])), row["lengths"]])
    return {
        "types.csv": [["key", *columns, "sizes", "near"]] + [
            [k, *(t[c] for c in columns), "|".join(offered_sizes(k)), "|".join(near_types(k))] for k, t in types.items()],
        "sizes.csv": [["key", "E", "F", "threads", "l_min", "l_max", "f_min", "f_max", "lf_max", "e9", "g6", "h7"]] + [
            _size(k, r) for k, r in SIZES.items() if r["family"] in families],
        "lengths.csv": [["key", "available", "offered", "printed"]] + listed,
        "threads.csv": [["key", "pitch"]] + [["M" + m, p] for m, p in pitches().items()],
    }
