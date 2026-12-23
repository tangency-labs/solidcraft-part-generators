"""Reader tables of the design, written from data/ (tools/tables): the data columns the code reader looks up, without their citations."""
from .catalogue import ALTERATIONS, LAYOUTS, OTHER_TYPES, RULES, SIZES, TYPES


def tables(design):
    if design != "lead-screw":
        raise ValueError(design)

    def pick(rows, columns):
        names = columns.split()
        return [["key", *names]] + [[k] + [str(r[c]) for c in names] for k, r in rows.items()]
    return {
        "types.csv": pick(TYPES, "layout hand center sizes l_max material surface near page"),
        "sizes.csv": pick(SIZES, "D P l_min l_max steps half page"),
        "layouts.csv": pick(LAYOUTS, "letters lengths inner single_len inner_len outer_len example page"),
        "other_types.csv": pick(OTHER_TYPES, "answer page"),
        "alterations.csv": pick(ALTERATIONS, "name page"),
        "rules.csv": [["key", "value"]] + [[k, str(v)] for k, v in RULES.items()],
    }
