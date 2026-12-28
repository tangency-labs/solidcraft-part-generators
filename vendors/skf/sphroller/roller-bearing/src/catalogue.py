"""Printed catalog rows and exact designation whitelist; no design tables are read here."""
from dataclasses import dataclass
from pathlib import Path
import re

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / 'data'
ROWS = read_csv(DATA / 'bearings.csv')
BEARINGS = {r['key']: r for r in ROWS}
# Printed sealed rows refuse as "sealed version, not modeled" via data/refused.csv.
REFUSED = {r['key']: r for r in read_csv(DATA / 'refused.csv')}
LETTERS = ('d', 'D', 'B', 'd2', 'D1', 'b', 'K', 'r12')
SERIES = ('222', '223')
NAME = 'SKF spherical roller bearings 222 and 223'
# Text bore fields intentionally take letters; the whitelist below refuses them.
CODE = re.compile(r'^(' + '|'.join(SERIES) + r')[ \-_./]?([A-Z0-9]{2})(?:[ \-_./]?(20))?(?:[ \-_./]?([A-Z2])(?:[ \-_./]?([A-Z0-9]{1,12}))?)?(?:[ \-_./]?([A-Z])(?:[ \-_./]?([A-Z0-9]{1,12}))?)?$', re.I | re.A)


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
    if m[3]:
        size += '/' + m[3]
    key = ''.join(v.upper() for v in m.groups() if v)
    r = BEARINGS.get(key)
    if r is None:
        raise ValueError(refusal(key, size))
    return Bearing(r['designation'], key, key, {k: num(r[k]) for k in LETTERS}, r['page'], r['dim_page'], r['source'])
