"""Reader tables of the two designs, written from data/ (tools/tables): the types with their ranges, the printed choices and the dowel diameters."""
from .catalogue import CHOICES, DOWELS, SELECTION, TYPES

PITCH = {"M8": "M8x1.25", "M10": "M10x1.5"}
COLUMNS = ("material", "coating", "widths", "t_min", "t_max", "a_min", "a_max", "b_min", "b_max", "b_open", "n_b_min")


def _dowel(key, row):
    lower = f"+{row['lower']:.3f}" if row["lower"] else "0"
    return f"diameter {row['nominal']} {'F7' if key.endswith('F') else 'H6'} ({lower}/+{row['upper']:.3f})"


def tables(design):
    form = {"alb33-hs-block": "HS", "alb33-vs-block": "VS"}[design]
    text = lambda v: "" if v is None else str(v)
    return {
        "types.csv": [["key", "holes", "page", *COLUMNS]] + [[k, str(t["holes"]), t["page"], *(text(t[c]) for c in COLUMNS)]
                                                             for k, t in TYPES.items() if t["form"] == form],
        "lists.csv": [["key", "items"]] + [[name, "|".join(items)] for name, items in CHOICES.items()],
        "selection.csv": [["key", "text"]] + [[k, PITCH[r["thread"]] + ", tapped through" if r["thread"] else f"diameter {r['diameter']}, through"]
                                              for k, r in SELECTION.items()],
        "dowels.csv": [["key", "drawn", "text"]] + [[k, f"{r['nominal'] + (r['lower'] + r['upper']) / 2:.4f}".rstrip("0"), _dowel(k, r)]
                                                    for k, r in DOWELS.items()],
    }
