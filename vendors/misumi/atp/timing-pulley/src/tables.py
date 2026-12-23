"""Reader tables of the design, written from data/ (tools/tables): what the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"atp-pulley"}
COLUMNS = {
    "teeth": "key teeth pd od hub_d flange_f e_ab e_d flange_t h_a h_b p_a p_b n_a n_b hu_a hu_b pu_a pu_b v_d_a v_d_b v_z_a v_z_b y_d y_qr".split(),
    "widths": "key belt_mm part_a part_w l_14_36 l_38_60 l_72 recess_h".split(),
    "inch": "key mm".split(),
    "keyways": "key b t".split(),
    "threads": "key d_from d_to thread size".split(),
    "types": "key material surface max_teeth".split(),
    "appearance": "key value".split(),
}


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    out = {}
    for name, columns in COLUMNS.items():
        with (DATA / (name + ".csv")).open(newline="") as f:
            out[name + ".csv"] = [columns] + [[row[c] for c in columns] for row in csv.DictReader(f)]
    return out
