"""Reader tables of the design, written from data/ (tools/tables): the data columns the code reader looks up, without their citations."""
from .catalogue import ACCURACY, LENGTHS, MARKS, REFUSED, SIZES, diameter, offered


def tables(design):
    if design != "fsi-ball-screw":
        raise ValueError(design)

    def pick(rows, columns):
        names = columns.split()
        return [["key", *names]] + [[k] + ["" if r[c] is None else str(r[c]) for c in names] for k, r in rows.items()]
    return {
        "sizes.csv": pick(SIZES, "d lead turns nut_d_min nut_l page"),
        "offered.csv": [["key", "items"]] + [[d, "|".join(offered(d))] for d in dict.fromkeys(map(diameter, SIZES))],
        "lengths.csv": pick(LENGTHS, "c0 c1 c2 c3 c4 c5 c6"),
        "accuracy.csv": pick(ACCURACY, "grade"),
        "marks.csv": pick(MARKS, "name"),
        "refused.csv": pick(REFUSED, "reason"),
        "lists.csv": [["key", "items"], ["accuracy", "|".join(ACCURACY)]],
    }
