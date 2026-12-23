"""The reader table of the design, written from data/profiles.csv (tools/tables)."""
from .catalogue import PROFILES, size_of


def _text(value):
    if value is None:
        return ""
    return f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "hrlflj-profile":
        raise ValueError(design)
    columns = ["key", "type", "material", "surface", "name", "length_min", "length_max", "length_step", "length_fixed", "tap", "page"]
    return {
        "profiles.csv": [columns + ["kind", "size"]] + [
            [_text(row[c]) for c in columns] + [str(i), size_of(row)] for i, row in enumerate(PROFILES.values(), 1)],
        "kinds.csv": [["key", "profile"]] + [[str(i), key] for i, key in enumerate(PROFILES, 1)],
    }
