"""US table selection for the migration audit; this does not build a model."""
import csv
import re

from .migration import DATA, refusal


def _rows(name):
    with (DATA / (name + '.csv')).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def split_selection(code):
    """Select a printed p.334 row, independently of future design tables.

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
    """Every available p.334 ordering combination, for later reader parity."""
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
    """Enumerate unambiguous p.337 dots only, for future reader parity."""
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
    """Enumerate unambiguous catalog codes for future reader parity."""
    return [typ + row['D'] + '-' + row['B']
            for row in _rows('through-holes') if row['ordering_conflict'] == 'false'
            for typ in row['types'].split('|')]
