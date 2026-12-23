"""Reader tables of the four designs, written from data/ (tools/tables)."""
import math

from .catalogue import HC, HC_THREADS, KC, KEYWAYS, KNOB_TYPES, KNOBS, MC, SC, SC_CORNERS, WHEEL_TYPES, WHEELS, knob_size, sizes, thick_type


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def key_top(bore, b, t):
    """The keyway floor above the axis: t above where the walls meet the bore (worked out here, the reader only looks it up)."""
    return math.sqrt((bore / 2) ** 2 - (b / 2) ** 2) + t


def _knobs(design):
    types = {k: t for k, t in KNOB_TYPES.items() if t["design"] == design}
    stud = design == "hok-threaded-knob"
    out = {"types.csv": [["key", "group", "step", "L_form", "longer", "thick", "material", "surface", "page"]] + [
        [k, t["group"], t["step"], t["L_form"] or "", k + "F" if t["L_form"] == "stock" and t["material"].startswith("303") else "",
         thick_type(k) if stud and t["group"] == "thin" else "", t["material"], t["surface"], str(t["page"])] for k, t in types.items()]}
    rows = []
    for group in ("thin", "thick"):
        for m in sizes(group):
            found = knob_size(group, m)
            rows.append([f"{group}-{m}", str(found[0]["L_stock"]), _text(found[0]["L_min"]), _text(found[0]["L_max"]),
                         "|".join(f"{r['A']:g}" for r in found)])
    out["sizes.csv"] = [["key", "L_stock", "L_min", "L_max", "A_list"]] + rows
    out["lists.csv"] = [["key", "items"], ["thin", "|".join(sizes("thin"))], ["thick", "|".join(sizes("thick"))]]
    if not stud:
        out["lists.csv"].append(["MC", "|".join(MC)])
    return out


def _wheels(design):
    types = {k: t for k, t in WHEEL_TYPES.items() if t["design"] == design}
    columns = ["handle", "tapped", "small_d", "untapped", "material", "surface", "handle_material", "page"]
    out = {"types.csv": [["key", *columns]] + [[k, *(str(t[c] or "") for c in columns)] for k, t in types.items()]}
    if design == "hok-slit-handwheel":
        rows = {k: r for k, r in WHEELS.items() if r["d_slit"]}
        out["sizes.csv"] = [["key", "d"]] + [[k, str(r["d_slit"])] for k, r in rows.items()]
    else:
        rows = WHEELS
        out["sizes.csv"] = [["key", "d_star", "d_std", "HC_min", "HC_max", "SC_min", "SC_max", "KC_list"]] + [
            [k, *(str(v) for v in (r["d_star"], r["d_std"], HC[k]["HC_min"], HC[k]["HC_max"], SC[k]["SC_min"], SC[k]["SC_max"])),
             "|".join(str(v) for d, v in KC if d == k)]
            for k, r in rows.items()]
        out["keyways.csv"] = [["key", "M", "b", "top"]] + [[f"{d}-{v}", str(m), _text(KEYWAYS[v][0]), f"{key_top(v, *KEYWAYS[v]):.4f}"]
                                                          for (d, v), m in KC.items()]
        out["taps.csv"] = [["key", "M"]] + [[str(v), str(r["M"])] for r in HC_THREADS.values() for v in range(r["HC_min"], r["HC_max"] + 1)]
        out["corners.csv"] = [["key", "C"]] + [[str(v), _text(r["C"])] for r in SC_CORNERS.values()
                                               for v in range(r["SC_min"], r["SC_max"] + 1)]
    out["lists.csv"] = [["key", "items"], ["D", "|".join(rows)]]
    return out


def tables(design):
    return _knobs(design) if design.endswith("-knob") else _wheels(design)
