"""The files of a release: the parts library (generator packages) and the packs of ready-made parts beside it (release-packs.toml).

Also the limits SolidCraft sets on an installed library. Both are silent for whoever makes the release: a zip over the first is
refused on installing, and packages over the second are never offered."""
from __future__ import annotations
import re, tomllib
from pathlib import Path

FILE = "release-packs.toml"
MAX_ENTRIES = 20_000        # zip entries, folders included (crates/ui-egui/src/workshop/library.rs)
MAX_UNPACKED = 4 * 1024**3  # bytes (same file)
MAX_PACKAGES = 256          # generator packages SolidCraft lists from one library (crates/engine/src/generator/installed.rs)
MAX_ASSET = 2 * 1024**3     # GitHub's limit for one release file, and the parts index's (scripts/check.py)


def load(root: Path) -> list[dict] | None:
    """The packs of release-packs.toml, or None when the repository has none: its library then holds the parts as well."""
    path = Path(root) / FILE
    return parse(path.read_text(encoding="utf-8")) if path.is_file() else None


def parse(text: str) -> list[dict]:
    packs = tomllib.loads(text).get("pack", [])
    seen: dict[str, str] = {}
    for p in packs:
        if set(p) - {"id", "name", "series", "vendors"} or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p.get("id", "")) or not p.get("name"):
            raise ValueError(f"{FILE}: a pack has an id (lower case, digits, single hyphens), a name, and series or vendors: {p}")
        if not (p.get("series") or p.get("vendors")):
            raise ValueError(f"{FILE}: pack {p['id']} takes nothing")
        for key in [p["id"], *p.get("series", []), *p.get("vendors", [])]:
            if key in seen:
                raise ValueError(f"{FILE}: {key} is in {seen[key]} and in {p['id']}")
            seen[key] = p["id"]
    if not packs:
        raise ValueError(f"{FILE}: no [[pack]]")
    return packs


def split(packs: list[dict], generators) -> dict[str, list]:
    """pack id -> its generators; every generator lands in exactly one pack."""
    series = {s: p["id"] for p in packs for s in p.get("series", [])}
    vendors = {v: p["id"] for p in packs for v in p.get("vendors", [])}
    out: dict[str, list] = {p["id"]: [] for p in packs}
    used = set()
    for g in generators:
        vendor, ser = g.dir.parent.parent.name, f"{g.dir.parent.parent.name}/{g.dir.parent.name}"
        used |= {vendor, ser}
        pack = series.get(ser) or vendors.get(vendor)
        if pack is None:
            raise ValueError(f"{FILE}: {g.id} is in no pack; add \"{ser}\" to a pack's series")
        out[pack].append(g)
    gone = sorted((set(series) | set(vendors)) - used)
    if gone:
        raise ValueError(f"{FILE}: no such vendor or series folder: {', '.join(gone)}")
    empty = [p for p, gens in out.items() if not gens]
    if empty:
        raise ValueError(f"{FILE}: pack {', '.join(empty)} is empty")
    return out


def asset(pack: dict, version: str) -> str:
    # Never "<library>-*.zip": the parts index finds the library's own zip by that pattern.
    return f"catalog-parts-{pack['id']}-{version}.zip"


def over_limits(entries: int, unpacked: int, packages: int) -> list[str]:
    """Why SolidCraft would not install a zip, or not offer all of it."""
    out = []
    if entries > MAX_ENTRIES:
        out.append(f"{entries} entries; SolidCraft installs a library of at most {MAX_ENTRIES}")
    if unpacked > MAX_UNPACKED:
        out.append(f"{unpacked} bytes unpacked; SolidCraft installs at most {MAX_UNPACKED}")
    if packages > MAX_PACKAGES:
        out.append(f"{packages} generator packages; SolidCraft lists {MAX_PACKAGES} from one library and leaves the others out without a word")
    return out


def uncovered(reports: list[dict]) -> list[str]:
    """Reports of the library and every pack (tools/release) -> the parts whose generator package the library does not ship."""
    shipped = {p for r in reports for p in r["packages"]}
    return [f"{r['asset']}: {gid} parts were made by package {design}, which no release file holds"
            for r in reports for gid, designs in sorted(r["designs"].items()) for design in sorted(designs) if design not in shipped]
