"""Independent reading of the 2019 US bracket tables; no design-table imports."""
from dataclasses import dataclass
from pathlib import Path
import csv
import re
from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
SERIES = DATA.parents[2] / "hfs/extrusion/data/series-common.csv"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


SIZES = {r["key"]: r for r in read(DATA / "sizes.csv")}
TYPES = {r["key"]: r for r in read(DATA / "types.csv")}
ACCESSORIES = {r["key"]: r for r in read(DATA / "accessories.csv")}


def series_values(size):
    """Resolve the existing extrusion's shared geometry, without another stored value."""
    profile = SIZES[size]["series_profile"]
    return {r["fills"]: float(r["value"]) for r in read(SERIES)
            if profile in r["applies"].split("|") and r["fills"] in
            ("mouth", "lip", "cavity", "depth", "core")}


@dataclass(frozen=True)
class Bracket:
    code: str
    part_type: str
    size: str
    cover: bool
    accessories: dict | None

    @property
    def spec(self):
        return SIZES[self.size]


def catalogue(code):
    """Read what is SOLD separately from whether its geometry has been modeled."""
    code = code.strip().upper()
    tokens = code.split("-")
    typ = tokens.pop(0)
    if typ not in TYPES:
        if re.fullmatch(r"HBLFSB?\d+", typ):
            raise ValueError("not sold on MISUMI US (2019 US catalog)")
        raise ValueError("not an HBLFS6 or HBLFS8 ordering code")
    size = TYPES[typ]["size"]
    cover = bool(tokens and tokens[0] == "C")
    if cover:
        tokens.pop(0)
    accessory = None
    if tokens:
        if len(tokens) != 1 or size + "-" + tokens[0] not in ACCESSORIES:
            raise ValueError("not sold on MISUMI US (2019 US catalog)")
        accessory = ACCESSORIES[size + "-" + tokens[0]]
        if typ.startswith("HBLFSB") and accessory["finishes"] == "plain":
            raise ValueError("not sold on MISUMI US (2019 US catalog)")
    return Bracket(code, typ, size, cover, accessory)


def parse(code, **opts):
    return hyphen.parse(code, catalogue)
