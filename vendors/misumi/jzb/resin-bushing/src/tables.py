"""Reader tables of both designs, written from data/ (tools/tables): bores, lengths, the a of each JZB code, the contradictory code."""
from .catalogue import CONFLICTS, SHORT_LEAD, SIZES, lengths


def tables(design):
    typ, other = {"jzb-straight": ("JZB", "JZF"), "jzb-shoulder": ("JZF", "JZB")}[design]
    rows = [["key", "items"], ["bores", "|".join(SIZES)]]
    rows += [[f"d{d}", "|".join(lengths(typ, d))] for d in SIZES] + [[f"other{d}", "|".join(lengths(other, d))] for d in SIZES]
    rows += [[f"a{d}", f"{SIZES[d]['lead']:g}"] for d in SIZES]
    rows += [[f"a{code[3:]}", f"{r['lead']:g}"] for code, r in SHORT_LEAD.items() if code.startswith(typ)]
    clash = [["key", "column", "dots"]] + [[code, r["column"], r["dots"]] for code, r in CONFLICTS.items()]
    return {"lists.csv": rows, "conflicts.csv": clash}
