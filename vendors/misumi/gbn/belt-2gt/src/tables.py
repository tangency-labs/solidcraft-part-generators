"""Reader tables of the design, written from data/ (tools/tables): the belt row and the widths the code reader looks up."""
import csv
from .catalogue import DATA


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design != "gbn-2gt":
        raise ValueError(design)
    # A table cell holds at most 512 characters: the printed length list is split in three parts the reader joins.
    belts = []
    for r in _rows("belts"):
        items = r["lengths"].split("|")
        size = -(-len(items) // 3)
        parts = ["|".join(items[i * size:(i + 1) * size]) for i in range(3)]
        belts.append([r["key"], r["type"], r["pitch"], r["H"], r["page"]] + parts)
    return {"belts.csv": [["key", "type", "pitch", "H", "page", "lengths1", "lengths2", "lengths3"]] + belts,
            "widths.csv": [["key", "code", "width_mm"]] + [[r[c] for c in ("key", "code", "width_mm")] for r in _rows("widths")]}
