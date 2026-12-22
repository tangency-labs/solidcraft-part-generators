"""Series-common dimensions (RULING E): the dimensions the catalog marks "common to all series", or draws identically on several profiles
of a series, are defined once, in data/series-common.csv, and every profile reads them from there. data/profiles.csv holds only what is
the profile's own (size, slot and bore layout, the printed table values, its own cavity features). This module merges the two into one
row per profile (the row the loader, tools/tables and the checker read) and refuses a profile row that still carries a value of its own
for a shared column.

series-common.csv columns: name; fills (the profile fields the value fills, separated by `|`; `field@key+key` limits one field to those
profiles, because the same drawn feature has different field names on different profiles); applies (profile keys separated by `|`, empty =
every profile); value; source, page, status, rows (the ids of sources.toml rows that cite it), note."""
from __future__ import annotations
from runtime.table import read_csv

# the columns of a merged row, in the order the design's table sections.csv has them (cite and note come from profiles.csv)
SECTION_COLS = ["key", "series", "w", "h", "corner_r", "mouth", "lip", "cavity", "d0", "floor_half", "depth", "tip_r", "slots", "bores",
                "tap_thread", "tap_depth", "published_area", "published_ix", "published_iy", "published_mass", "wrench_h", "wrench_j",
                "wrench_k", "wrench_d", "groove_d", "groove_w", "core", "pitch", "void_hw", "void_hh", "void_sh", "void_r", "cross_web",
                "cross_arm_hw", "cross_arm_r", "cross_notch_deg", "cross_notch_r", "wrench_modelled", "void_at", "groove_angle",
                "void_hw_printed", "hollow", "arm_hw", "arm_r", "fweb", "mweb", "core_r", "cham", "cav_r", "notch_deg", "notch_r", "leg", "mill_d"]
# the columns only the 2525 and 2550 have (their lobed bores, pockets and cavity shoulder): a table of its own, lobed.csv, because SolidCraft caps
# a design table at 64 columns
LOBED_COLS = ["void_fh", "lobe_r", "lobe_d", "lobe_w", "pk_skin", "pk_ro", "pk_rl", "pk_wing", "pk_hw", "pk_cap"]
# the shared values only the free sections (S33 p.2689) read: the web of their cavities from a slot flank, and the two side grooves of the EFS slot floor
FREE_COLS = ["shape_web", "hollow_side8", "hollow_skin8", "hollow_r8", "groove_side_at", "groove_side_angle", "groove_side_d"]
DERIVED = {"void_hh"}      # filled by the merge from two shared values, never typed anywhere
BORE_D = "bore_d"          # not a column of its own: it is the third number of each bore "x:y:d"

def fills(row: dict) -> list[tuple[str, frozenset | None]]:
    """The (field, profiles) pairs of one series-common row; profiles None = every profile the row applies to."""
    # An empty fills cell names a construction value read directly by free.inner8.
    out = []
    for item in filter(None, row["fills"].split("|")):
        f, _, keys = item.partition("@")
        out.append((f, frozenset(keys.split("+")) if keys else None))
    return out

def applies(row: dict) -> frozenset | None:
    return frozenset(row["applies"].split("|")) if row["applies"] else None

def shared_for(key: str, common: list[dict]) -> dict[str, tuple[str, str]]:
    """{field: (common row name, value)} for one profile."""
    out: dict[str, tuple[str, str]] = {}
    for r in common:
        ap = applies(r)
        if ap is not None and key not in ap:
            continue
        for f, only in fills(r):
            if only is not None and key not in only:
                continue
            if f in out:
                raise ValueError(f"series-common.csv: {f} is filled twice for {key} ({out[f][0]} and {r['name']})")
            out[f] = (r["name"], r["value"])
    return out

def merge(profile_rows: list[dict], common: list[dict]) -> list[dict]:
    """One merged row per profile: profiles.csv plus series-common.csv. Raises ValueError for a profile row that carries its own value
    for a shared column, for a series-common row that names an unknown profile, field or value, and for a shared field no column has."""
    keys = [r["key"] for r in profile_rows]
    names = [r["name"] for r in common]
    if len(set(names)) != len(names):
        raise ValueError("series-common.csv: a name appears twice")
    for r in common:
        if not r["value"].strip():
            raise ValueError(f"series-common.csv: {r['name']} has no value")
        if not (r["source"].strip() and r["page"].strip()):
            raise ValueError(f"series-common.csv: {r['name']} has no source and page")
        for k in (applies(r) or frozenset()) | {k for _, only in fills(r) for k in (only or ())}:
            if k not in keys:
                raise ValueError(f"series-common.csv: {r['name']} names the unknown profile {k}")
        for f, _ in fills(r):
            if f not in SECTION_COLS and f not in LOBED_COLS and f not in FREE_COLS and f != BORE_D:
                raise ValueError(f"series-common.csv: {r['name']} fills the unknown field {f}")
    out = []
    for pr in profile_rows:
        sh = shared_for(pr["key"], common)
        for f, (name, _) in sh.items():
            if f != BORE_D and (pr.get(f) or "").strip():
                raise ValueError(f"data/profiles.csv: profile {pr['key']} carries its own value ({pr[f]}) for {f}, which is shared "
                                 f"(series-common.csv: {name}): remove it from the profile row")
        for f in DERIVED:
            if (pr.get(f) or "").strip():
                raise ValueError(f"data/profiles.csv: profile {pr['key']} carries a value for {f}, which follows from the pitch and the core")
        m = dict(pr)
        for f, (_, v) in sh.items():
            if f != BORE_D:
                m[f] = v
        if BORE_D in sh:
            # a bore written x:y takes the shared diameter; one written x:y:d keeps its own (the 3030's four corner holes: the 6 series
            # 3060 page has none, so no shared row sizes them)
            m["bores"] = "|".join(b if b.count(":") == 2 else f"{b}:{sh[BORE_D][1]}" for b in pr["bores"].split("|")) if pr["bores"] else ""
        for c in SECTION_COLS + LOBED_COLS + FREE_COLS:
            m.setdefault(c, "")
        if m["void_hw"] or m["cross_web"]:        # the cavity's roof and floor: bore centre less half the core, both printed
            m["void_hh"] = repr(float(m["pitch"]) / 2 - float(m["core"]) / 2)
        out.append(m)
    return out

def load(profiles_csv, common_csv) -> tuple[list[dict], list[dict]]:
    common = read_csv(common_csv)
    return merge(read_csv(profiles_csv), common), common
