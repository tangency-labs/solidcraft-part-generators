"""Reader tables of each design, written from data/ (tools/tables): types, sizes, printed lists and the step of L."""
from runtime.table import read_csv

from .catalogue import BUSHING, DATA, DOUBLE, SET_1, SET_2, SETS, SINGLE, TYPES, WHEEL, numbers, two_carriages_from

SIZE_COLUMNS = {
    WHEEL: ("wheels.csv", ["key", "seal", "radial_load", "thrust_load", "K"]),
    BUSHING: ("bushings.csv", ["key", "screw", "X", "H"]),
    SINGLE: ("single-tracks.csv", ["key", "l_min", "l_max", "N", "P"]),
    DOUBLE: ("double-tracks.csv", ["key", "l_min", "l_max", "N", "P"]),
    SET_1: ("sets.csv", ["key", "l_min", "l_max", "wheel", "fixed_bushing", "adjusting_bushing", "screw", "d1", "d2"]),
    SET_2: ("sets.csv", ["key", "l_min", "l_max", "wheel", "fixed_bushing", "adjusting_bushing", "screw", "d1", "d2"]),
}
TYPE_COLUMNS = ["key", "name", "material", "surface", "hardness", "temperature", "page"]


def pick(name, columns, keep=lambda row: True):
    """Rows of a data file, cell for cell as written there."""
    return [columns] + [[row[c] for c in columns] for row in read_csv(DATA / name) if keep(row)]


def tables(design):
    if design not in SIZE_COLUMNS:
        raise ValueError(design)
    file, columns = SIZE_COLUMNS[design]
    first = next(t for t, row in TYPES.items() if row["design"] == design)
    out = {
        "types.csv": pick("types.csv", TYPE_COLUMNS, lambda row: row["design"] == design),
        "sizes.csv": pick(file, columns),
        "lists.csv": [["key", "items"], ["no", "|".join(numbers(first))]],
    }
    if design in (SINGLE, DOUBLE, SET_1, SET_2):
        out["drawing.csv"] = pick("drawing.csv", ["key", "value"], lambda row: row["key"] in ("length_step", "hole_end", "hole_pitch"))
        out["alterations.csv"] = pick("alterations.csv", ["key", "part_type", "surface", "page"])
    if design == SET_2:
        out["two.csv"] = [["key", "two_min"]] + [[no, str(two_carriages_from(no))] for no in SETS]
    return out
