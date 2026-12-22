"""Codes for tools/parity on misumi.hfs.extrusion, made from its data/*.csv: every type x profile x a spread of lengths x each
alteration (including boundary probes), then targeted invalid ones."""
from __future__ import annotations
import random
from runtime.table import read_csv

TAP = ["LTP", "RTP", "TPW"]
HELI = ["LHP", "RHP", "HPW"]
WRENCH = [s + r + o for s in "LR" for r in "CWE" for o in "HVP"]
OTHER_ALT = ["FL", "FR", "SC", "CW", "X5", "X8"]
OTHER_TYPES = ["NFSF5", "HFSF5", "HFSFB5", "NFST5", "HFST5", "HFSTB5", "HFSH5", "HFSC5",
               "NEFS6", "NEFSB6", "GFS6", "NFSL6", "HFSL6", "HFSLB6", "NFS6", "NFSB6", "HFSF6", "HFSFB6", "NEFSF6", "EFSF6", "EFSFB6",
               "NFSF6", "HFST6", "HFSTB6", "NEFST6", "EFST6", "EFSTB6", "HFSH6", "EFSH6", "HFSC6", "EFSC6"]

def _sold(types, profile):
    return sorted(r["type"] for r in types if not r["profiles"] or profile in r["profiles"].split("|"))

def _token(key):
    """The size as the ordering code writes it: 30A20 -> 20, R2020 -> 2020, 2020 -> 2020 (the type carries the 30A / R)."""
    if key.startswith("E"):
        return key[1:]
    if key.startswith("8"):
        return key[1:]
    if key[0] in "RP":
        return key[1:]
    return key.split("A", 1)[1] if "A" in key else key

def _fmt(x):
    return f"{x:g}" if x == int(x) else repr(x)

def _us_types(types, not_sold, fixed_only):
    """types.csv as the US catalog sells it: without the (type, size) pairs of not_sold.csv and those sold in a fixed length only."""
    drop = not_sold | fixed_only
    return [dict(r, profiles="|".join(p for p in r["profiles"].split("|") if (r["type"], p) not in drop)) for r in types
            if not r["profiles"] or any((r["type"], p) not in drop for p in r["profiles"].split("|"))]

def codes(gen, n, seed=20261208):
    if n < 0:
        raise ValueError("n must be non-negative")
    d = gen.dir / "data"
    rng = random.Random(seed)
    types = read_csv(d / "types.csv")
    # the merged rows the design reads (data/profiles.csv plus data/series-common.csv, written by tools/tables): a shared value such as
    # tap_depth lives only in series-common.csv
    profiles = [r for t in sorted((gen.dir / "parametric").glob("*/tables/sections.csv")) for r in read_csv(t)]     # every design's profiles
    fixed = read_csv(d / "fixed.csv")
    par = {r["name"]: float(r["value"]) for r in read_csv(d / "params.csv") if r["unit"]}
    lmin, lmax, step = par["l_min"], par["l_max"], par["l_step"]
    alltypes = sorted({r["type"] for r in types})
    not_sold = {(r["type"], r["size"]) for r in read_csv(d / "not_sold.csv")}
    fixed_only = {tuple(v.split(":")) for r in read_csv(d / "params.csv") if r["name"] == "fixed_only" for v in r["value"].split("|")}
    types = _us_types(types, not_sold, fixed_only)
    tokens = {(t, _token(p["key"])) for p in profiles for t in _sold(types, p["key"])}      # the (type, size) pairs that are sold
    milled = [r for t in sorted((gen.dir / "parametric").glob("*/tables/milled.csv")) for r in read_csv(t)]       # the HFSP5 sizes (the base section's key in `base`)
    tokens |= {("HFSP5", m["size"]) for m in milled}
    base_tap = {p["key"]: float(p["tap_depth"] or 15.0) for p in profiles}
    out, seen = [], set()

    def add(code, kind):
        if code not in seen:
            seen.add(code); out.append((code, kind))

    def length():
        return rng.randrange(int(lmin / step), int(lmax / step) + 1) * step

    for p in profiles:
        key = p["key"]
        prof = _token(key)                                       # what the code says after the type
        sold = _sold(types, key)
        tapd = float(p["tap_depth"] or 15.0)
        spread = [lmin, lmin + step, 2 * tapd, 2 * tapd + step, 120.0, 500.0, 1500.0, 1500.5, lmax - step, lmax]
        spread += [length() for _ in range(n)]
        for t in sold:
            for L in spread:
                add(f"{t}-{prof}-{_fmt(L)}", "valid" if lmin <= L <= lmax else "invalid: length out of range")
            for L in (2 * tapd - step, 30.0):
                add(f"{t}-{prof}-{_fmt(L)}-TPW", "candidate")
        t0 = sold[0]
        every = TAP + HELI + WRENCH + OTHER_ALT
        for a in every:           # each alteration alone, on a short, a middle and a long part
            for L in (60.0, 250.0, 500.0, 1000.0, 1600.0, 4000.0):
                add(f"{t0}-{prof}-{_fmt(L)}-{a}", "candidate")
        for a in every:           # each alteration after the others that make it legal
            for b in TAP + ["LCH", "RCH", "LWV", "REH"]:
                add(f"{t0}-{prof}-800-{b}-{a}", "candidate")
        for _ in range(4 * n):    # random combinations, every type
            alts = rng.sample(every, rng.randint(1, 5))
            t = rng.choice(sold)
            L = rng.choice([60.0, 120.0, 250.0, 300.0, 500.0, 1000.0, 1500.0, 2000.0, length()])
            add(f"{t}-{prof}-{_fmt(L)}-" + "-".join(alts), "candidate")
        for t in sold:            # wrench holes against a length that just fits, and one that does not, with and without FL / FR
            for L in (60.0, 80.0, 100.0, 110.0, 120.0, 130.0, 140.0):
                for combo in ("LEH", "REV-FR", "LEH-REH-FL-FR", "LWH-RWV"):
                    add(f"{t}-{prof}-{_fmt(L)}-{combo}", "candidate")
        # targeted invalid codes
        notsold = [t for t in alltypes if t not in sold]
        for t in notsold:
            ambiguous = (t, prof) in tokens                       # a sold (type, size) of another profile with the same size
            if not ambiguous and (t, prof) not in fixed_only:
                add(f"{t}-{prof}-500", "invalid: type not sold in this profile")
                add(f"K{t}-{prof}-4000", "invalid: K type not sold in this profile")
        for t in OTHER_TYPES:
            add(f"{t}-{prof}-500", "invalid: valid catalog type, not drawn")
        for L in (lmin - step, lmin - 1, 0.0, lmax + step, lmax + 1, 99999.0, 100.25, 100.3, 123.4, 500.75, 1000.1):
            add(f"{t0}-{prof}-{_fmt(L)}", "invalid: length out of range or off the step")
        add(f"{t0}-{prof}", "invalid: no length")
        add(f"{t0}-{prof}-500-", "invalid: trailing separator")
        add(f"{t0}-{prof}-500--LTP", "invalid: empty alteration")
        for a in ("LTP", "RTP", "TPW", "LCH", "SC", "FL"):
            add(f"{t0}-{prof}-500-{a}-{a}", "invalid: alteration twice")
        add(f"{t0}-{prof}-500-LTP-TPW", "invalid: end tapped twice")
        add(f"{t0}-{prof}-500-TPW-RTP", "invalid: end tapped twice")
        add(f"{t0}-{prof}-500-LCH-LEV", "invalid: two wrench options, one end")
        add(f"{t0}-{prof}-500-FL", "invalid: FL without a hole")
        add(f"{t0}-{prof}-500-LCH-FR", "invalid: FR on the other end")
        add(f"{t0}-{prof}-500-X5", "invalid: X5 without a hole")
        add(f"{t0}-{prof}-500-LCH-X5", "invalid: X5 on the 5 series")
        add(f"{t0}-{prof}-1501-SC", "invalid: SC over 1500")
        add(f"{t0}-{prof}-500-ZZ", "invalid: unknown alteration")
        add(f"{t0}-{prof}-500-LXH", "invalid: unknown alteration")
        add(f"{t0}-{prof}-500-LCQ", "invalid: unknown alteration")
        add(f"{t0}-{prof}-500-L", "invalid: unknown alteration")
        add(f"{t0}-{prof}-500-LCHH", "invalid: unknown alteration")
        add(f"{t0}-{prof}-500-ltp", "valid" if p["tap_thread"] else "invalid: end tapping not modeled on this profile")
        add(f"{t0.lower()}-{prof}-500", "valid")
        add(f"  {t0}-{prof}-500 ", "valid")
        for t in sold:
            add(f"K{t}-{prof}-1000-LTP", "invalid: alteration on a K type")
            add(f"K{t}-{prof}-999", "invalid: K length not sold")
            add(f"K{t}-{prof}-4000.5", "invalid: K length not sold")
    for r in fixed:               # every sold fixed length, and the neighbours that are not sold
        for prof in r["profiles"].split("|"):
            if prof not in {p["key"] for p in profiles}:
                continue
            tok = _token(prof)
            for L in map(int, r["lengths"].split("|")):
                add(f"K{r['type']}-{tok}-{L}", "valid")
                add(f"K{r['type']}-{tok}-{L - 1}", "invalid: K length not sold")
                add(f"K{r['type']}-{tok}-{L + 500}", "invalid: K length not sold")
            for L in (1000, 4000):
                if str(L) not in r["lengths"].split("|"):
                    add(f"K{r['type']}-{tok}-{L}", "invalid: K length not sold")
    mlo, mhi = par["l_min_milled"], par["l_max_milled"]
    for m in milled:              # the HFSP5 (S35 p.2690): 100-3000 mm, tapping, and the counterbore / wrench hole codes that are valid and refused
        tok = m["size"]; tapd = base_tap[m["base"]]
        spread = [mlo, mlo + step, 2 * tapd, 2 * tapd + step, 120.0, 500.0, 1500.0, 1500.5, mhi - step, mhi] + [length() for _ in range(n)]
        for L in spread:
            add(f"HFSP5-{tok}-{_fmt(L)}", "valid" if mlo <= L <= mhi else "invalid: length out of range")
        for L in (mlo - step, 99.0, 50.0, mhi + step, 3001.0, 4000.0, 100.25, 100.3, 500.75):
            add(f"HFSP5-{tok}-{_fmt(L)}", "invalid: length out of range or off the step")
        for a in TAP:
            for L in (100.0, 250.0, 500.0, 1000.0, 3000.0):
                add(f"HFSP5-{tok}-{_fmt(L)}-{a}", "candidate")
        for L in (2 * tapd - step, 2 * tapd, 30.0):
            add(f"HFSP5-{tok}-{_fmt(L)}-TPW", "candidate")
        for a in ("Z5", "Z6", "XA20", "XB45", "XC80.5", "XD120", "XE7", "D7", "AV100", "BV120", "CV1000", "DV1880", "EV1900", "Z5-XA20", "D7-AV100", "LTP-Z6-XA20"):
            add(f"HFSP5-{tok}-2000-{a}", "candidate")
        for a in ("LCH", "LEV", "RWH", "LCP", "FL", "FR", "SC", "CW", "X5", "X8", "LHP", "HPW", "ZZ", "Z7", "Z", "XA", "XF20", "XA20.", "XA2.0.1", "AV", "D8", "D", "FV100", "AV.5"):
            add(f"HFSP5-{tok}-500-{a}", "invalid: not an alteration of the HFSP5")
        add(f"HFSP5-{tok}-500-LTP-LTP", "invalid: alteration twice")
        add(f"HFSP5-{tok}-500-LTP-TPW", "invalid: end tapped twice")
        add(f"HFSP5-{tok}-500-Z5-Z5", "invalid: alteration twice")
        add(f"KHFSP5-{tok}-1000", "invalid: K type not sold in this profile")
        add(f"KHFSP5-{tok}-4000", "invalid: K type not sold in this profile")
        add(f"HFSP5-{tok}", "invalid: no length")
        add(f"hfsp5-{tok}-500-ltp", "valid")
        add(f"  HFSP5-{tok}-500 ", "valid")
        for t in ("HFS5", "HFSB5", "NFS5", "CAF5", "HFSY5"):
            if (t, tok) not in tokens:
                add(f"{t}-{tok}-500", "invalid: type not sold in this profile")
    for c in ("HFSP5-1515-500", "HFSP5-3030-500", "HFSP5-2060-3000.5", "HFSP6-2020-500", "HFSP5-2020-500--LTP"):
        add(c, "invalid: unknown size or type")
    have = {(r["type"], q) for r in fixed for q in r["profiles"].split("|")}
    for p in profiles:            # a sold type with no fixed length row for the profile (the page's fixed table lacks it): no K code
        for t in _sold(types, p["key"]):
            if (t, p["key"]) not in have:
                add(f"K{t}-{_token(p['key'])}-4000", "invalid: K type not sold in this profile")
    for t, q in sorted(not_sold):         # listed in an older catalog only
        add(f"{t}-{q}-500", "invalid: not sold on MISUMI US")
        add(f"K{t}-{q}-4000", "invalid: not sold on MISUMI US")
    for t, q in sorted(fixed_only):
        add(f"{t}-{q}-500", "invalid: sold in a fixed length only")
        add(f"K{t}-{q}-4000", "valid")
        add(f"K{t}-{q}-1000", "invalid: not a fixed length of this profile")
    for t in alltypes:            # other series, unknown profiles and types, malformed
        other = t[:-1] + ("6" if t.endswith("5") else "5")        # the same type name in the other series
        if (other, "3030") not in tokens:
            add(f"{other}-3030-100", "invalid: type not sold in the 3030" if t.endswith("5") else "invalid: 5 series type with a 6 series size")
        if (other, "2020") not in tokens:
            add(f"{other}-2020-100", "invalid: type of the other series with this size")
        if (t, "3030") not in tokens:
            add(f"{t}-3030-500", "invalid: unknown profile")
            add(f"K{t}-3030-4000", "invalid: unknown profile")
        add(f"{t}-1515-500", "invalid: unknown profile")
        if (t, "20") not in tokens:
            add(f"{t}-20-500", "invalid: malformed profile")
        add(f"{t}-202020-500", "invalid: malformed profile")
    for t in ("NFS6", "HFS6"):
        for q in ("30300",):         # the valid 6 series size that is not modeled yet
            add(f"{t}-{q}-500", "invalid: valid size, not modeled yet")
    for c in ("ABC5-2020-500", "HFS7-2020-500", "HFS-2020-500", "5-2020-500", "KK" + alltypes[0] + "-2020-500", "HFS5_2020_500",
              "", "HFS5", "HFS5-2020-abc", "HFS5-2020--500", "HFS5-2020-500-LTP-"):
        add(c, "invalid: malformed code")
    return out

def expected(part) -> dict:
    """The checker's Extrusion, as SolidCraft's reader's configuration row, parameter values and properties."""
    def end(side):
        w = part.wrench.get(side)
        return (w["rows"], 0 if w["orient"] == "H" else 1, w["shift"]) if w else (0, 0, 0.0)
    (lr, ld, ls), (rr, rd, rs) = end("L"), end("R")
    spec = part.spec
    axis = spec.mill_axis                    # an HFSP5: the section is the HFS5 one it is cut from (profile and configuration), the milled faces are the two mill_* switches
    p = {"part_type": part.type.removeprefix("K") if part.fixed else part.type, "profile": spec.skey, "length": part.length,
         "fixed": "1" if part.fixed else "0", "tap_l": "1" if "L" in part.end_tap else "0", "tap_r": "1" if "R" in part.end_tap else "0",
         "wl_rows": lr, "wl_dir": ld, "wl_shift": ls, "wr_rows": rr, "wr_dir": rd, "wr_shift": rs}
    if part.wrench:
        p["wh_d"] = part.wrench_d
    p["mill_z"] = "1" if axis == "Z" else "0"
    p["mill_y"] = "1" if axis == "Y" else "0"
    if part.spec.free:                       # the second design (the other shapes): the size as the code writes it, no profile or wrench values
        p = {"part_type": p["part_type"], "size": _token(part.profile), "length": part.length, "fixed": p["fixed"], "tap_l": p["tap_l"], "tap_r": p["tap_r"],
             "mill_z": p["mill_z"], "shape_revision": "2"}          # new input gets the newest shape (docs/designs.md)
    return {"configuration": spec.skey, "parameters": p,
            "properties": {"description": part.description, "material": part.material, "surface": part.surface,
                           "tolerance": part.tolerance, "notes": part.notes, "type_name": part.type}}
