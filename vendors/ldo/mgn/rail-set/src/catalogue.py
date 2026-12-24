"""LDO MGN miniature linear rails with one carriage: ordering-code parser and drawing dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: LDO Motors drawing "MGN LINEAR RAIL LDO-MGN9H/C", rev. A, 9/12/20 (LDO-MGN9_Linear_Rail_RevA.pdf)
  - S2: LDO Motors drawing "MGN LINEAR RAIL LDO-MGN12H/C", rev. A, 9/12/20 (LDO-MGN12_Linear_Rail_RevA.pdf)
  - S3: LDO's Voron kit bills of materials (docs.ldomotors.com), and its Positron V3.2 bill of materials, which name
    the stainless rails LDO-SLR9H-...Z0, LDO-SLR12H-...Z0 and Z1, SLR9C-1R-227Z1 and SLR12C-1R-235Z1.
LDO prints no drawing of the stainless SLR rails. Their dimensions are taken from S1 and S2, the MGN sheets that LDO's
distributor gives as the SLR datasheet; stainless steel and the Z0/Z1 preload come from S3's names and are not drawn.
The drawings print the end distance E without a value and no block clearance H1, lubrication port, seal or maximum
length: those are appearance (data/appearance.csv, data/limits.csv) and never checked. Public drawings only; no LDO CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
BLOCKS, LOOK, RAILS = {}, {}, {}
for _r in read_csv(DATA / "blocks.csv"):
    BLOCKS[(_r["size"], _r["block"])] = dict(H=num(_r["H"]), W=num(_r["W"]), B=num(_r["B"]), C=num(_r["C"]),
                                             L1=num(_r["L1"]), L=num(_r["L"]), M=_r["M"], M_depth=num(_r["M_depth"]))
for _r in read_csv(DATA / "appearance.csv"):
    LOOK[(_r["size"], _r["block"])] = dict(H1=num(_r["H1"]), lip=num(_r["lip"]), Gn=num(_r["Gn"]), H2=num(_r["H2"]))
for _r in read_csv(DATA / "rails.csv"):
    RAILS[_r["size"]] = dict(WR=num(_r["WR"]), HR=num(_r["HR"]), D=num(_r["D"]), h=num(_r["h"]), d=num(_r["d"]),
                             P=num(_r["P"]))
for _r in read_csv(DATA / "limits.csv"):
    RAILS[_r["size"]].update(Es=num(_r["Es"]), max_len=num(_r["max_len"]))
for (size, block), row in BLOCKS.items():
    # Derived from printed values: the drawings center the block and its holes on the rail.
    row.update(N=(row["W"] - RAILS[size]["WR"]) / 2, B1=(row["W"] - row["B"]) / 2)

MATERIAL = {"SLR": "stainless steel (LDO kit BOM name; not drawn)", "MGN": "Gr15 bearing steel (S1/S2 note 8)"}
# The same spellings as the design's templates (parametric/*/generator.toml): ASCII, numbers without leading zeros, and one
# separator allowed between two fields ("SLR9H-1R-300 Z0").
CODE = re.compile(r"""^(?:(?P<ldo>LDO)-)?(?P<series>SLR|MGN)(?:_?(?P<wide>W))?_?(?P<size>7|9|12|15)_?(?P<block>[CH])
                      -(?:(?P<count>[0-9])_?R-)?(?P<length>[1-9][0-9]{0,4})(?:_?(?P<preload>Z[0-3]))?$"""
                  .replace("_?", r"[-\ _/.]?"), re.I | re.A | re.X)


@dataclass
class LdoRail:
    code: str
    series: str
    size: str
    block_type: str
    n_blocks: int
    rail_length: float
    holes: int
    end_distance: float
    preload: str | None
    material: str
    block: dict
    rail: dict
    look: dict
    notes: list
    caps: bool = False
    shape_revision: int = 2                  # the newest shape; 1 (a saved part) keeps a bore in each carriage end face


def holes_for(length: float, P: float, Es: float) -> tuple[int, float]:
    """Symmetric holes at the printed pitch, the most that keep E >= Es (appearance: LDO prints E without a value)."""
    n = int((length - 2 * Es) // P) + 1
    return n, (length - (n - 1) * P) / 2


def parse(code: str, caps: bool = False) -> LdoRail:
    m = CODE.match(code.strip())
    if not m or m["wide"] and m["series"].upper() == "MGN":
        raise ValueError(f"LDO rail code: invalid code {code!r}; expected e.g. SLR9H-1R-450, SLR12H-1R-400Z1 or LDO-MGN9C-1R-300")
    series, size, block = m["series"].upper(), m["size"], m["block"].upper()
    if series == "MGN" and not m["ldo"]:
        raise ValueError("an MGN code without the LDO- prefix is HIWIN's (hiwin.mg.rail-set); LDO's is LDO-MGN...")
    if caps:
        raise ValueError("the LDO drawings show no bolt caps")
    if m["wide"]:
        raise ValueError(f"SLRW{size}{block}: LDO's wide SLRW rails are not modeled")
    if (size, block) not in BLOCKS:
        raise ValueError(f"{series}{size}{block} is not modeled: this generator is built from LDO's MGN9 and MGN12 drawings")
    if m["preload"] and (series != "SLR" or m["preload"].upper() not in ("Z0", "Z1")):
        raise ValueError("LDO names preload Z0 or Z1 on SLR rails only; the MGN drawings print one light-clearance preload")
    count = int(m["count"] or 1)
    if count != 1:
        raise ValueError("LDO lists its size 9 and 12 rails with one carriage (1R)")
    rail = RAILS[size]
    L = float(m["length"])
    if L > rail["max_len"]:
        raise ValueError(f"this generator builds {series}{size} rails up to {int(rail['max_len'])} mm; LDO prints no maximum")
    n, E = holes_for(L, rail["P"], rail["Es"])
    if n < 1:
        raise ValueError("the rail must hold at least one mounting hole")
    if BLOCKS[(size, block)]["L"] > L:
        raise ValueError("the carriage is longer than the rail")
    preload = (m["preload"] or "").upper() or None
    normalized = f"{'LDO-' if series == 'MGN' else ''}{series}{size}{block}-1R-{int(L)}{preload or ''}"
    notes = [] if series == "MGN" else ["dimensions from the LDO MGN drawing; stainless steel and preload not drawn"]
    return LdoRail(code=normalized, series=series, size=size, block_type=block, n_blocks=1, rail_length=L,
                   holes=n, end_distance=E, preload=preload, material=MATERIAL[series],
                   block=BLOCKS[(size, block)], rail=rail, look=LOOK[(size, block)], notes=notes)


if __name__ == "__main__":
    import json, sys
    for c in sys.argv[1:] or ["SLR9H-1R-450", "SLR9H-1R-240Z0", "LDO-MGN12C-1R-300"]:
        print(json.dumps({k: v for k, v in asdict(parse(c)).items() if k not in ("block", "rail", "look")}))
