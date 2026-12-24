"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import LENGTHS, SIZES, TYPES, numbers


def tables(design):
    if design != "gdt-rail":
        raise ValueError(design)
    channel = [r for r in SIZES.values() if r["type"] == "GDC"]
    return {
        "types.csv": [["key", "meaning", "material", "numbers"]] + [[k, r["meaning"], r["material"], "|".join(numbers(k))] for k, r in TYPES.items()],
        "slots.csv": [["key", "E", "F", "G", "H"]] + [[r["key"], r["E"], r["F"], r["G"], r["H"]] for r in channel],
        "masses.csv": [["key", "kg_per_m"]] + [[k, r["kg_per_m"]] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["lengths", "|".join(LENGTHS)]],
    }
