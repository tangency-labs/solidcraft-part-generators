"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FORMS, LIMITS, SIZES, THREADS, TYPES, shown


def tables(design):
    if design != "wta-tapped-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "material", "surface"]] + [[t, r["form"], r["material"], r["surface"]] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "sizes.csv": [["key", "m", "t"]] + [[s, r["m"], r["t"]] for s, r in SIZES.items()],
        "threads.csv": [["key", "pitch", "t", "t_factor"]] + [[m, r["pitch"], r["t"], r["t_factor"]] for m, r in THREADS.items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
