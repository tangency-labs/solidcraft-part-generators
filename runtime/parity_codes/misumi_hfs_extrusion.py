"""Codes for tools/parity on misumi.hfs.extrusion, made from its data/*.csv: every type x profile x a spread of lengths x each
alteration (including boundary probes), then targeted invalid ones."""
from __future__ import annotations
import random
from runtime.table import read_csv

TAP = ["LTP", "RTP", "TPW"]
HELI = ["LHP", "RHP", "HPW"]
WRENCH = [s + r + o for s in "LR" for r in "CWE" for o in "HVP"]
OTHER_ALT = ["FL", "FR", "SC", "CW", "X5", "X8"]
OTHER_TYPES = ["NFSF5", "HFSF5", "HFSFB5", "NFST5", "HFST5", "HFSTB5", "HFSH5", "HFSC5", "HFSR5"]

def _sold(types, profile):
    return sorted(r["type"] for r in types if not r["profiles"] or profile in r["profiles"].split("|"))

def _fmt(x):
    return f"{x:g}" if x == int(x) else repr(x)

def codes(gen, n, seed=20261208):
    if n < 0:
        raise ValueError("n must be non-negative")
    d = gen.dir / "data"
    rng = random.Random(seed)
    types = read_csv(d / "types.csv")
    # the merged rows the design reads (data/profiles.csv plus data/series-common.csv, written by tools/tables): a shared value such as
    # tap_depth lives only in series-common.csv
    profiles = read_csv(gen.dir / "parametric" / "hfs-extrusion" / "tables" / "sections.csv")
    fixed = read_csv(d / "fixed.csv")
    par = {r["name"]: float(r["value"]) for r in read_csv(d / "params.csv")}
    lmin, lmax, step = par["l_min"], par["l_max"], par["l_step"]
    alltypes = sorted({r["type"] for r in types})
    out, seen = [], set()

    def add(code, kind):
        if code not in seen:
            seen.add(code); out.append((code, kind))

    def length():
        return rng.randrange(int(lmin / step), int(lmax / step) + 1) * step

    for p in profiles:
        prof = p["key"]
        sold = _sold(types, prof)
        tapd = float(p["tap_depth"])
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
            add(f"{t}-{prof}-500", "invalid: type not sold in this profile")
            add(f"K{t}-{prof}-4000", "invalid: K type not sold in this profile")
        for t in OTHER_TYPES:
            add(f"{t}-{prof}-500", "invalid: valid catalogue type, not drawn")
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
        add(f"{t0}-{prof}-500-ltp", "valid")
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
            for L in map(int, r["lengths"].split("|")):
                add(f"K{r['type']}-{prof}-{L}", "valid")
                add(f"K{r['type']}-{prof}-{L - 1}", "invalid: K length not sold")
                add(f"K{r['type']}-{prof}-{L + 500}", "invalid: K length not sold")
            for L in (1000, 4000):
                if str(L) not in r["lengths"].split("|"):
                    add(f"K{r['type']}-{prof}-{L}", "invalid: K length not sold")
    for t in alltypes:            # other series, unknown profiles and types, malformed
        add(f"{t[:-1]}6-3030-100", "invalid: 6 series")
        add(f"{t[:-1]}6-2020-100", "invalid: 6 series")
        add(f"{t}-3030-500", "invalid: unknown profile")
        add(f"{t}-1515-500", "invalid: unknown profile")
        add(f"{t}-20-500", "invalid: malformed profile")
        add(f"{t}-202020-500", "invalid: malformed profile")
        add(f"K{t}-3030-4000", "invalid: unknown profile")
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
    p = {"part_type": part.type.removeprefix("K") if part.fixed else part.type, "profile": part.profile, "length": part.length,
         "fixed": "1" if part.fixed else "0", "tap_l": "1" if "L" in part.end_tap else "0", "tap_r": "1" if "R" in part.end_tap else "0",
         "wl_rows": lr, "wl_dir": ld, "wl_shift": ls, "wr_rows": rr, "wr_dir": rd, "wr_shift": rs}
    if part.wrench:
        p["wh_d"] = part.wrench_d
    return {"configuration": part.profile, "parameters": p,
            "properties": {"description": part.description, "material": part.material, "surface": part.surface,
                           "tolerance": part.tolerance, "notes": part.notes, "type_name": part.type}}
