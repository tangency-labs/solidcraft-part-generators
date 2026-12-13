"""Catalog reader; independent of the design tables."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
with (DATA / 'blocks.csv').open() as stream:
    BLOCKS = {row['model']: row for row in csv.DictReader(stream)}
with (DATA / 'rails.csv').open() as stream:
    RAILS = {row['size']: row for row in csv.DictReader(stream)}
with (DATA / 'end-jigs.csv').open() as stream:
    END_JIGS = {(row['size'], row['material']): row for row in csv.DictReader(stream)}
with (DATA / 'installation.csv').open() as stream:
    INSTALLATION = {row['size']: row for row in csv.DictReader(stream)}
with (DATA / 'protection-lengths.csv').open() as stream:
    PROTECTION_LENGTHS = {(row['model'], row['protection']): row for row in csv.DictReader(stream)}
with (DATA / 'protection-thickness.csv').open() as stream:
    PROTECTION_THICKNESS = {row['size']: row for row in csv.DictReader(stream)}
@dataclass(frozen=True)
class Block:
    code: str
    model: str
    size: str
    preload: str
    accuracy: str
    @property
    def spec(self):
        return BLOCKS[self.model]
def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith('CRGR'):
        raise ValueError('p.173: interchangeable rail requires a rail recipe; rails are not modeled')
    if re.match(r'CRG[HLW]\d+(?:CA|HA|CC|HC)E', code):
        raise ValueError('p.173: E special block has no standard dimension table; not modeled')
    if re.match(r'CRG[HLW]\d+(?:CA|HA|CC|HC)\d+R', code):
        raise ValueError('p.173: matched rail with blocks requires an assembly recipe; assemblies are not modeled')
    match = re.fullmatch(r'(CRG[HLW](15|20|25|30|35|45|55|65)(?:CA|HA|CC|HC))(Z0|ZA|ZB)(H|P|SP|UP)(?:\+(ZZ|KK|DD))?\+CS', code)
    if not match:
        raise ValueError('p.173: interchangeable CRG block requires size, CA/HA (square) or CC/HC (flange), Z0/ZA, H/P, optional +ZZ/+KK/+DD, and +CS')
    model, size, preload, accuracy, protection = match.groups()
    if model not in BLOCKS:
        raise ValueError('pp.183–185: block type, size and load/mounting combination is not tabulated')
    if preload == 'ZB':
        raise ValueError('p.173: ZB preload is restricted to non-interchangeable matched assemblies')
    if accuracy in ('SP', 'UP'):
        raise ValueError('p.173: SP/UP accuracy is restricted to non-interchangeable matched assemblies')
    if protection:
        raise ValueError('pp.178–179: optional seal extension is not modeled')
    return Block(code, model, size, preload, accuracy)
