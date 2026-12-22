"""Independent US catalog table selection; this does not build a model."""
import csv
import re

from .migration import DATA, refusal

PARENTHESIZED = 'CONFLICT: parenthesized alternatives need material applicability review (p.332)'


def _rows(name):
    with (DATA / (name + '.csv')).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def split_selection(code):
    """Select a printed p.334 row, independently of design tables.

    Success establishes catalog availability only, not model support. Preserve
    source text and return fresh dictionaries so callers cannot alter the audit.
    """
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    match = re.fullmatch(r'(PSCSP|SSCSP|SCNPAW|SCNPA|SCSP)([1-9][0-9]*)-([1-9][0-9]*)', code)
    if not match:
        raise ValueError('split standard rule: TYPE<D>-<B>, with integer D and B; no added options')
    part_type, bore, width = match.groups()
    rows = _rows('split-standard')
    sizes = [row for row in rows if row['D'] == bore]
    if not sizes:
        raise ValueError('D must be listed in the 2019 US p.334 split standard table')
    selected = next((row for row in sizes if row['B'] == width), None)
    if selected is None:
        widths = ', '.join(row['B'] for row in sizes)
        raise ValueError('B must be one of ' + widths + ' for D' + bore + ' (2019 US p.334)')
    if part_type not in selected['types'].split('|'):
        raise ValueError(part_type + ' is unavailable at D' + bore + '-B' + width
                         + ' in the 2019 US p.334 availability columns')
    material = next(row for row in _rows('split-standard-types') if row['type'] == part_type)
    return dict(selected, type=part_type, material=material['material'],
                finish=material['finish'], screw_material=material['screw_material'])


def split_samples():
    """Every available p.334 ordering combination, for reader parity."""
    return [part_type + row['D'] + '-' + row['B']
            for row in _rows('split-standard') for part_type in row['types'].split('|')]


def counterbored_selection(code):
    """Select p.337 catalog evidence without claiming geometry support.

    Availability dots select types; dimension-table stars remain source evidence.
    The ambiguous percent sign is refused pending source clarification.
    """
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    match = re.fullmatch(r'(PSCSGT|SSCSGT|SCSGT|PSCSG|SSCSG|SCSG)([1-9][0-9]*)-([1-9][0-9]*)', code)
    if not match:
        raise ValueError('counterbored rule: TYPE<D>-<B>, with integer D and B; no added options')
    part_type, bore, width = match.groups()
    sizes = [row for row in _rows('counterbored') if row['D'] == bore]
    if not sizes:
        raise ValueError('D must be listed in the 2019 US p.337 counterbored table')
    row = next((row for row in sizes if row['B'] == width), None)
    if row is None:
        raise ValueError('B must be one of ' + ', '.join(row['B'] for row in sizes)
                         + ' for D' + bore + ' (2019 US p.337)')
    if part_type in row['uncertain_types'].split('|'):
        raise ValueError('CONFLICT: 2019 US p.337 availability cell is a percent sign, not a dot')
    if part_type not in row['types'].split('|'):
        raise ValueError(part_type + ' is unavailable at D' + bore + '-B' + width
                         + ' in the 2019 US p.337 availability columns')
    material = next(item for item in _rows('counterbored-types') if item['type'] == part_type)
    return dict(row, type=part_type, material=material['material'],
                finish=material['finish'], screw_material=material['screw_material'],
                holes=material['holes'])


def counterbored_samples():
    """Enumerate unambiguous p.337 dots only, for reader parity."""
    return [part_type + row['D'] + '-' + row['B']
            for row in _rows('counterbored') for part_type in row['types'].split('|')]


def through_selection(code):
    """Audit printed p.338 availability; no geometry support is claimed."""
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    match = re.fullmatch(r'(PSCSM|SSCSM|SCSM|PSCSW|SSCSW|SCSW)([1-9][0-9]*)-([1-9][0-9]*)', code)
    if not match:
        raise ValueError('through-hole rule: TYPE<D>-<B>, integer D and B; no added options')
    typ, bore, width = match.groups()
    sizes = [row for row in _rows('through-holes') if row['D'] == bore]
    if not sizes:
        raise ValueError('D must be listed in the 2019 US p.338 table')
    row = next((row for row in sizes if row['B'] == width), None)
    if row is None:
        raise ValueError('B must be one of ' + ', '.join(r['B'] for r in sizes)
                         + ' for D' + bore + ' (2019 US p.338)')
    if row['ordering_conflict'] == 'true':
        raise ValueError('CONFLICT: p.338 D18 tapped-only footnote and shared availability cells')
    if typ not in row['types'].split('|'):
        raise ValueError(typ + ' unavailable: p.338 availability columns and starred-width rule')
    material = next(r for r in _rows('through-holes-types') if r['type'] == typ)
    return dict(row, type=typ, material=material['material'], finish=material['finish'],
                screw_material=material['screw_material'], mounting=material['mounting'])


def through_samples():
    """Enumerate unambiguous catalog codes for reader parity."""
    return [typ + row['D'] + '-' + row['B']
            for row in _rows('through-holes') if row['ordering_conflict'] == 'false'
            for typ in row['types'].split('|')]


def shoulder_selection(code):
    """Select p.347 evidence; aluminum availability remains a source conflict."""
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    match = re.fullmatch(r'(PSCSBN|SSCSBN|SCSBN|PSCSLS|SSCSLS|SCSLS|SCSNAW|SCSNAB|SCSLAW|SCSLAB)([1-9][0-9]*)-([1-9][0-9]*)', code)
    if not match:
        raise ValueError('shoulder rule: TYPE<D>-<Ds>, integer D and Ds; no added options')
    typ, bore, shoulder = match.groups()
    sizes = [r for r in _rows('shoulder') if r['D'] == bore]
    if not sizes:
        raise ValueError('D must be listed in the 2019 US p.347 table')
    row = next((r for r in sizes if r['Ds'] == shoulder), None)
    if row is None:
        raise ValueError('Ds must be one of ' + ', '.join(r['Ds'] for r in sizes)
                         + ' for D' + bore + ' (2019 US p.347)')
    if typ in ('SCSNAW', 'SCSNAB', 'SCSLAW', 'SCSLAB'):
        raise ValueError('CONFLICT: p.347 aluminum type note allows starred Ds; footnote excludes starred Ds')
    if typ not in row['types'].split('|'):
        raise ValueError(typ + ' unavailable in p.347 availability columns')
    material = next(r for r in _rows('shoulder-types') if r['type'] == typ)
    return dict(row, type=typ, width=row['B'] if material['shoulder'] == 'short' else row['B1'],
                material=material['material'], finish=material['finish'],
                screw_material=material['screw_material'])


def shoulder_samples():
    """Enumerate unambiguous steel and stainless codes, for supported designs."""
    return [typ + r['D'] + '-' + r['Ds'] for r in _rows('shoulder')
            for typ in r['types'].split('|')
            if typ not in ('SCSNAW', 'SCSNAB', 'SCSLAW', 'SCSLAB')]


def slit_selection(code):
    """Select unambiguous p.332 rows for the recipe.

    Parenthesized alternatives are preserved as evidence and refused until
    their material applicability is established. Z intervals remain intervals.
    """
    code = code.strip().upper()
    message = refusal(code)
    if message:
        raise ValueError(message)
    match = re.fullmatch(r'(SCSAW|SCSAB|SCSA|PSCS|SSCS|SCS)([1-9][0-9]*)-([1-9][0-9]*)', code)
    if not match:
        raise ValueError('slit standard rule: TYPE<D>-<B>, integer D and B; no added options')
    typ, bore, width = match.groups()
    row = next((r for r in _rows('slit-standard') if r['D'] == bore and r['B'] == width), None)
    if row is None:
        raise ValueError('D and B must be listed in 2019 US p.332')
    if typ not in row['types'].split('|'):
        raise ValueError('type unavailable for this D and B in 2019 US p.332')
    if any('/' in row[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y')):
        raise ValueError(PARENTHESIZED)
    return dict(row, type=typ)


def slit_samples():
    """Unambiguous availability only; availability only."""
    return [typ + r['D'] + '-' + r['B'] for r in _rows('slit-standard')
            if not any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))
            for typ in r['types'].split('|') if typ]
