"""Independent code and catalog-table reader. No design tables or recipe are read here."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

NAME = 'EDC shaft end caps'
SERIES = 'edc'
PAGE = 1056
DYNAMIC = None
TYPES = ['EDCB', 'EDCM', 'EDCS']
NOTE = 'Recess opens on the right (x=T); its floor is x=T-F. Ds is a reference rim diameter. R0.5max at the internal root is omitted. Surface roughness and finish are not checked; no screws are included.'
PATTERN = re.compile('(?P<typ>EDCB|EDCM|EDCS)(?P<size>[^-]+)(?:-(?P<alt>[A-Z0-9]{1,32}))?', re.I)
DATA = Path(__file__).resolve().parents[1] / 'data'
with (DATA / 'sizes.csv').open(newline='') as stream:
    SIZES = {r['key']: r for r in csv.DictReader(stream)}

class NotPrinted(ValueError):
    pass

def usage(code):
    return f"`{code}` is not a MISUMI {NAME} ordering code"

def problem(code, size, value, alt):
    page = f" (2019 US catalog p.{PAGE})"
    if size not in SIZES:
        return code + ': size ' + size + ' is not printed' + page
    if DYNAMIC:
        if not re.fullmatch(r'[1-9][0-9]{0,2}', value):
            return code + ': use whole millimeters for ' + DYNAMIC + page
        row = SIZES[size]
        if not float(row['low']) <= int(value) <= float(row['high']):
            return code + ': ' + DYNAMIC + ' is outside the printed range ' + row['low'] + ' to ' + row['high'] + page
    if SERIES == 'fcl':
        if alt != 'DKC':
            base = code.rsplit('-', 1)[0] if alt else code
            return code + ': only the DKC h6 version is modeled; use ' + base + '-DKC' + page
    elif alt:
        return code + ': option ' + alt + ' is not printed; use ' + code.rsplit('-', 1)[0] + page
    return ''

@dataclass(frozen=True)
class Part:
    code: str
    part_type: str
    key: str
    value: float
    row: dict
    source: str = 'S1'
    page: int = PAGE

    def n(self, key):
        return float(self.row[key])

    @property
    def length(self):
        return self.value if DYNAMIC == 'length' else self.n('T')

def parse(code, **opts):
    text = code.strip().upper()
    if opts:
        raise ValueError('No order options are supported')
    found = PATTERN.fullmatch(text)
    if not found:
        raise NotPrinted(usage(text))
    fields = found.groupdict()
    typ, size = fields['typ'], fields['size']
    # Choice fields in the design template keep adjacent series from claiming one another's codes.
    if size not in SIZES:
        raise NotPrinted(usage(text))
    value, alt = fields.get('value') or '', fields.get('alt') or ''
    if message := problem(text, size, value, alt):
        raise ValueError(message)
    return Part(text, typ, size, float(value or 0), dict(SIZES[size]))
