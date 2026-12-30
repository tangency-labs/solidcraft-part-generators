"""Catalog designations and dimensions, read independently from data/, never the recipe tables."""
from dataclasses import dataclass
from pathlib import Path
from runtime.fieldtemplate import Template, default_no_match
from runtime.table import num, read_csv

NAME = 'SKF Needle roller and cage assemblies K'
MANIFEST = {'name': 'SKF Needle roller and cage assemblies K', 'parameters': {'shaft': {'type': 'text', 'min': 1, 'max': 12}, 'race': {'type': 'text', 'min': 1, 'max': 12}, 'series': {'type': 'choice', 'values': ['K']}, 'size': {'type': 'text', 'min': 1, 'max': 40}, 'tail': {'type': 'text', 'min': 1, 'max': 12}, 'extra': {'type': 'text', 'min': 1, 'max': 12}}, 'template': [{'pattern': '{series}{shaft}x{race}x{size}[-{tail}][-{extra}]'}]}
TEMPLATES = Template.parse('{series}{shaft}x{race}x{size}[-{tail}][-{extra}]',
                           {'series': MANIFEST['parameters']['series']['values']}, MANIFEST['parameters'])
DATA = Path(__file__).resolve().parent.parent / 'data'
ROWS = read_csv(DATA / 'bearings.csv')
BEARINGS = {r['key']: r for r in ROWS}
REFUSALS = {r['key']: r for r in read_csv(DATA / 'refused.csv')}
LETTERS = ('Fw', 'Ew', 'U')
PREFIXES = ('K',)

@dataclass
class Bearing:
    code: str
    key: str
    row: str
    values: dict
    page: str
    dim_page: str
    source: str
    kind: str


def parse(code, **opts):
    if opts:
        raise ValueError('these parts have no order options')
    fields = TEMPLATES.match(code.strip())
    if fields is None:
        raise ValueError(default_no_match(code, NAME))
    key = fields['series'].upper() + fields['shaft'].upper() + 'X' + fields['race'].upper() + 'X' + fields['size'].upper()
    key += fields.get('tail', '').upper() + fields.get('extra', '').upper()
    if True:
        key = key.replace('.', '')
    if key in REFUSALS:
        raise ValueError(REFUSALS[key]['reason'])
    if key.startswith('BK'):
        raise ValueError('BK is described on p.585 but has no offered sizes in SKF product table 7.2 (pp.618-623); no closed-end dimensions are supplied')
    row = BEARINGS.get(key)
    if row is None:
        # Longest offered numeric stem: name the exact printed alternative, not an inferred suffix.
        candidates = [r for k, r in BEARINGS.items() if key.startswith(r['stem'])]
        if candidates:
            longest = max(len(r['stem']) for r in candidates)
            names = ', '.join(r['designation'] for r in candidates if len(r['stem']) == longest)
            raise ValueError(key + ': unlisted designation or suffix; printed: ' + names)
        raise ValueError(key + ': no offered size in SKF catalog pp.' + '614-617' + '; only printed designations are accepted')
    values = {k: num(row[k]) for k in LETTERS}
    values['d'], values['D'], values['B'] = values['Fw'], values['Ew'], values['U']
    return Bearing(row['designation'], key, row['configuration'], values,
                   row['page'], row['dim_page'], row['source'], row['kind'])
