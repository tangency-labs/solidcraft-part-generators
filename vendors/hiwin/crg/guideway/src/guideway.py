"""Catalogue reader; independent of the design tables."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
with (DATA / 'blocks.csv').open() as stream:
    BLOCKS = {row['model']: row for row in csv.DictReader(stream)}
@dataclass(frozen=True)
class Block:
    code: str
    model: str
    size: str
    @property
    def spec(self):
        return BLOCKS[self.model]
def parse(code, **opts):
    code = code.strip().upper()
    match = re.fullmatch(r'(CRGH(15|20|25|30|35|45|55|65)(?:CA|HA))(Z0|ZA)(H|P)(?:\+(ZZ|KK|DD))?\+CS', code)
    if not match:
        raise ValueError('p.173: interchangeable CRGH block requires size, CA/HA, Z0/ZA, H/P, optional ZZ/KK/DD, and +CS; other forms are not implemented')
    model, size, preload, accuracy, protection = match.groups()
    if model not in BLOCKS:
        raise ValueError('p.183: CRGH15HA is not tabulated')
    if protection:
        raise ValueError('pp.178–179: optional seal extension is not modelled')
    return Block(code, model, size)
