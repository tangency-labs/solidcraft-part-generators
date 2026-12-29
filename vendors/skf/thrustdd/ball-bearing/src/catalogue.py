"""Printed catalog rows and exact designation whitelist; no design tables are read here."""
from dataclasses import dataclass
from pathlib import Path
import re

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / 'data'
ROWS = read_csv(DATA / 'bearings.csv')
SCALED = {r['key']: r for r in read_csv(DATA / 'scaled.csv')}
for row in ROWS:
    drawn = SCALED[row['key']]
    row['housing_t'] = drawn['housing_t']
    row['shaft_D'] = drawn['shaft_D']
BEARINGS = {r['key']: r for r in ROWS}
REFUSED = {r['key']: r for r in read_csv(DATA / 'refused.csv')}
LETTERS = ('d', 'D', 'H', 'B', 'D1', 'r12', 'r34', 'housing_t', 'shaft_D')
SERIES = ('522', '523')
NAME = 'SKF double direction thrust ball bearings 522 and 523'
# Text bore fields intentionally take letters; the whitelist below refuses them.
CODE = re.compile(r'^(' + '|'.join(SERIES) + r')[ \-_./]?([A-Z0-9]{2})(?:[ \-_./]?([A-Z])(?:[ \-_./]?([A-Z0-9]{1,12}))?)?(?:[ \-_./]?([A-Z])(?:[ \-_./]?([A-Z0-9]{1,12}))?)?$', re.I | re.A)


def sizes():
    out = {}
    for r in ROWS:
        out.setdefault(r['size'], []).append(r['designation'])
    return {k: ', '.join(v) for k, v in out.items()}


SIZES = sizes()


def refusal(key, size):
    if key in REFUSED:
        return REFUSED[key]['reason']
    if size in SIZES:
        return key + ': not a printed designation; offered for ' + size + ': ' + SIZES[size] + '; unlisted clearance, heat treatment and grease suffixes are refused'
    return key + ': not a printed size of ' + NAME + '; use a designation from the cited product table'


@dataclass
class Bearing:
    code: str
    key: str
    row: str
    values: dict
    page: str
    dim_page: str
    source: str


def parse(code, **opts):
    if opts:
        raise ValueError('these bearings have no order options')
    m = CODE.fullmatch(code.strip())
    if not m:
        raise ValueError('`' + code.strip()[:40] + '` is not a ' + NAME + ' ordering code')
    size = m[1].upper() + m[2].upper()
    key = ''.join(v.upper() for v in m.groups() if v)
    r = BEARINGS.get(key)
    if r is None:
        raise ValueError(refusal(key, size))
    return Bearing(r['designation'], key, key, {k: num(r[k]) for k in LETTERS}, r['page'], r['dim_page'], r['source'])
