"""SKF GE radial spherical plain bearings: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: SKF catalog "Spherical plain bearings and rod ends": the product table "Radial spherical plain bearings, steel/steel,
    metric sizes, d 4 - 40 mm" (printed p.104: GE .. E, GE .. ES) and the product table "Maintenance-free radial spherical
    plain bearings, steel/PTFE sintered bronze, metric sizes, d 4 - 60 mm" (printed p.132: GE .. C, GE .. CJ2).
Printed here: bore d, outside diameter D, inner ring width B, outer ring width C, the angle of tilt, the load ratings and the mass.
The sphere diameter dk is NOT printed in these tables, so the ball is appearance (data/appearance.csv, never checked).
Public catalog pages only; no SKF CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
BEARINGS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "bearings.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
# Designations the same tables print that this generator does not draw: refused with their page.
UNMODELLED = {r["key"]: r["page"] for r in read_csv(DATA / "unmodelled.csv")}
# The same spellings as the design's template: ASCII, no leading zero, one separator allowed between two parts ("GE 5 E" as SKF prints it).
CODE = re.compile(r"^GE(?:_?(H))?_?([1-9][0-9]{0,2})_?(ES-2RS|ES-2LS|ESL|ES|E|CJ2|C)$".replace("_?", r"[- _/.]?"), re.I | re.A)
END_RATIO = 0.35  # appearance, approximate: data/appearance.csv sphere_end_ratio


@dataclass
class Bearing:
    code: str
    suffix: str
    key: str
    d: float
    D: float
    B: float
    C: float
    tilt: float
    page: str
    source: str
    sliding_pair: str

    @property
    def sphere_radius(self) -> float:
        """Appearance only: the sphere radius the model draws (dk / 2)."""
        end = self.d / 2 + END_RATIO * (self.D - self.d) / 2
        return (end * end + (self.B / 2) ** 2) ** 0.5


def parse(code: str, **opts) -> Bearing:
    if opts:
        raise ValueError("SKF GE bearings have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"SKF GE bearing: invalid code {code!r}; expected e.g. GE5E, GE12E, GE15ES, GE6C or GE35CJ2")
    size, suffix = m[2], m[3].upper()
    key = f"GE{'H' if m[1] else ''}{size}{suffix}"
    row = BEARINGS.get(key)
    if row is None:
        if key in UNMODELLED:
            raise ValueError(f"{key} (SKF catalog p.{UNMODELLED[key]}) is not modeled")
        if suffix == "ESL":
            raise ValueError(f"{key}: the ESL multi-groove version (SKF catalog p.104, on request) is not modeled")
        if m[1] or suffix not in TYPES:
            raise ValueError(f"{key}: the SKF catalog prints no such designation (pp.104, 106, 108 and 132)")
        kind = TYPES[suffix]
        raise ValueError(f"GE{size}{suffix}: {size} is not a listed {suffix} size (SKF catalog p.{kind['page']}); listed: {kind['listed']}")
    kind = TYPES[suffix]
    return Bearing(code=row["key"], suffix=suffix, key=row["key"], d=row["d"], D=row["D"], B=row["B"], C=row["C"], tilt=row["a"],
                   page=str(kind["page"]), source=kind["source"], sliding_pair=kind["sliding_pair"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GE5E", "GE6C", "GE35CJ2"]:
        print(parse(c))
