"""Reader tables of the design, written from data/ (tools/tables): the data columns the code reader looks up, without their citations."""
from .catalogue import ALTERATIONS, ENDS, RULES, SIZES, TYPES


def tables(design):
    if design != "bssc-ball-screw":
        raise ValueError(design)

    def pick(rows, columns):
        names = columns.split()
        return [["key", *names]] + [[k] + [str(r[c]) for c in names] for k, r in rows.items()]
    return {
        "types.csv": pick(TYPES, "configurable screw_material nut_material collar_material example example_page page"),
        "sizes.csv": pick(SIZES, "d lead l_min l_max root_d page"),
        "ends.csv": pick(ENDS, "f_min f_max p_list page"),
        "alterations.csv": pick(ALTERATIONS, "name page"),
        "rules.csv": [["key", "value"], ["f_per_p", str(RULES["f_per_p"])]],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }
