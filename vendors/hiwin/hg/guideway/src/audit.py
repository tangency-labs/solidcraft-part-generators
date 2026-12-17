"""Compare extracted printed pp.37-43 tables with retained catalog data.

Run as a module with the local page text file and optional HGH/HGL/HGWA/HGWB/HGWC/HGRT/LENGTHS table. This is a
source transcription audit, not a geometry check. No PDF library is required.
"""
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).parents[1] / 'data'
FIELDS = ('H H1 N W B B1 C L1 L K1 K2 G thread T H2 H3 '
          'WR HR D h d P Es bolt dynamic static MR MP MY mass rail_mass').split()


def printed_rows(text, family="HGH"):
    if family not in ("HGH", "HGL", "HGWA", "HGWB", "HGWC"):
        raise ValueError("Unsupported block source table")
    flange = family.startswith('HGW')
    series, mount = (family[:3], family[3]) if flange else (family, 'A')
    fields = list(FIELDS)
    if flange:
        fields.insert(fields.index('H2'), 'T1')
        if mount != 'A':
            fields.insert(fields.index('H2'), 'T2')
    chunks = re.split(r'\b('+series+r'\d+[CH]'+mount+r')\b', text)
    rows, shared, shared_code = {}, None, None
    for code, body in zip(chunks[1::2], chunks[2::2]):
        tokens = body.split()
        if code[5] == 'C':
            if len(tokens) != len(fields):
                raise ValueError(f'{code}: expected {len(fields)} cells, got {len(tokens)}')
            row = dict(zip(fields, tokens))
            shared = row
            shared_code = code
        else:
            # The final row is followed by the publication footer.
            if 'G99TE24-2410' in body:
                tail = body.split('G99TE24-2410')[0]
                # B/C page text places the side-view labels after the last row.
                if family in ('HGWB', 'HGWC'):
                    tail = tail.split('\nL1\n')[0]
                tokens = tail.split()
            if shared is None or shared_code[3:5] != code[3:5] or len(tokens) != (9 if flange else 10):
                raise ValueError(f'{code}: invalid merged-cell row')
            row = dict(shared)
            changed = ['L1', 'L', 'K1', 'dynamic', 'static', 'MR', 'MP', 'MY', 'mass']
            if not flange:
                changed.insert(0, 'C')
            row.update(zip(changed, tokens))
        if code in rows:
            raise ValueError(f'Duplicate row: {code}')
        rows[code] = row
    sizes = ('15','20','25','30','35','45','55','65') if family != 'HGL' else ('15','25','30','35','45','55')
    expected = {series+s+load+mount for s in sizes
                for load in ('C' if s == '15' else 'CH')}
    if set(rows) != expected:
        raise ValueError('Printed model rows are incomplete or unexpected')
    return rows


def equal(a, b):
    try:
        return Decimal(a) == Decimal(b)
    except InvalidOperation:
        return a == b


def audit(text, family="HGH"):
    published = printed_rows(text, family)
    blocks = {r['size']: r for r in read_csv(DATA/(family[:3].lower()+'.csv'))}
    details = {r['key']: r for r in read_csv(DATA/'block-details.csv')}
    rails = {r['size']: r for r in read_csv(DATA/'rails.csv')}
    masses = {r['key']: r for r in read_csv(DATA/'rail-masses.csv')}
    errors, count = [], 0
    for code, row in published.items():
        size, load = code[3:5], code[5].lower()+'a'
        b, d, r = blocks[size], details[code], rails[size]
        retained = {k: b[k] for k in ('H','H1','N','W','B','B1')}
        retained.update({k: b[k+'_'+load] for k in ('C','L1','L')})
        retained['thread'] = b['M']
        if family.startswith('HGW'):
            if family == 'HGWB':
                retained['thread'] = 'Ø'+b['hole_d_cb']
            retained['T1'] = d['T1']
            if family != 'HGWA':
                retained['T2'] = d['T2']
        else:
            retained['thread'] += 'x'+b['l']
        retained.update({k: d[k] for k in ('K1','K2','G','T','H2','H3')})
        retained.update({k: r[k] for k in ('WR','HR','D','h','d','P','Es','bolt')})
        retained['mass'] = d['mass_kg']
        retained['rail_mass'] = masses['HGR'+size+'R']['mass_kg_m']
        for label, actual in retained.items():
            count += 1
            if not equal(row[label], actual):
                errors.append(f'{code} {label}: printed {row[label]}, retained {actual}')
    return count, errors


def audit_bottom_rail(text):
    """Audit printed p.43 table (6), including nominal thread and pitch.

    The model retains the nominal thread only; the printed thread pitch is
    parsed for completeness but is not claimed as helical geometry.
    """
    pattern = (r'^HGR(\d{2})T\s+(\S+)\s+(\S+)\s+'
               r'(M\d+)\s*x\s*(\S+)P\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$')
    rows = {}
    for line in text.splitlines():
        if not line.startswith('HGR'):
            continue
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError('Malformed bottom-rail source row')
        size, *values = match.groups()
        if size in rows:
            raise ValueError('Duplicate bottom-rail source row')
        rows[size] = dict(zip(('WR', 'HR', 'S', 'thread_pitch', 'hT', 'P', 'Es', 'mass'), values))
    rails = {r['size']: r for r in read_csv(DATA/'rails.csv')}
    masses = {r['key']: r for r in read_csv(DATA/'rail-masses.csv')}
    if set(rows) != set(rails):
        raise ValueError('Bottom-rail source sizes are incomplete or unexpected')
    errors, count = [], 0
    for size, row in rows.items():
        # Thread pitch must be numeric even though only the nominal S is modeled.
        if Decimal(row['thread_pitch']) <= 0:
            raise ValueError('Invalid printed thread pitch')
        retained = {k: rails[size][k] for k in ('WR', 'HR', 'S', 'hT', 'P', 'Es')}
        retained['mass'] = masses['HGR'+size+'T']['mass_kg_m']
        for label, actual in retained.items():
            count += 1
            if not equal(row[label], actual):
                errors.append(f'HGR{size}T {label}: printed {row[label]}, retained {actual}')
    return count, errors


def audit_rail_lengths(text):
    """Audit p.37 table 2-1-27 and its printed Eq.2.1 pairs.

    Standard lengths are checked against printed pitch/end distance, independently
    of the retained tables. The extracted short rows omit trailing empty columns.
    """
    sizes = ('15', '20', '25', '30', '35', '45', '55', '65')
    if not re.search(r'Item\s+' + r'\s+'.join('HG'+s for s in sizes), text):
        raise ValueError('Missing or unexpected rail-length column headings')
    def cells(label):
        matches = re.findall(r'^'+re.escape(label)+r'\s+([^\n]+)', text, re.M)
        if len(matches) != 1:
            raise ValueError('Missing or duplicate rail-length row: '+label)
        values = matches[0].replace(',', '').split()
        if len(values) != len(sizes):
            raise ValueError('Truncated rail-length row: '+label)
        return [Decimal(v) for v in values]
    pitches = cells('Pitch (P)')
    ends = cells('Distance to End (Es)')
    maxima = cells('Max. Length')
    rails = {r['size']: r for r in read_csv(DATA/'rails.csv')}
    params = {r['name']: r['value'] for r in read_csv(DATA/'params.csv')}
    errors, count = [], 0
    for i, size in enumerate(sizes):
        for label, value, retained in (('P', pitches[i], rails[size]['P']),
                                       ('Es', ends[i], rails[size]['Es']),
                                       ('max_len', maxima[i], params['max_len'])):
            count += 1
            if value != Decimal(retained):
                errors.append(f'HG{size} {label}: printed {value}, retained {retained}')
    standard = text.split('Standard Length L(n)\n', 1)
    if len(standard) != 2:
        raise ValueError('Missing standard-length table')
    body = standard[1].split('Pitch (P)', 1)[0]
    max_rows = re.findall(r'^Max\. Standard Length (.+)$', text, re.M)
    if len(max_rows) != 1:
        raise ValueError('Missing or duplicate maximum standard-length row')
    lines = body.strip().splitlines() + max_rows
    expected_counts = (8, 8, 8, 8, 7, 7, 7, 4, 3, 8)
    if len(lines) != len(expected_counts):
        raise ValueError('Incomplete standard-length table')
    for line, expected in zip(lines, expected_counts):
        pairs = re.findall(r'([\d,]+)\s*\((\d+)\)', line)
        if len(pairs) != expected or re.sub(r'([\d,]+)\s*\((\d+)\)', '', line).strip():
            raise ValueError('Malformed standard-length pairs')
        # The last two short rows start at HG20 and HG25 respectively.
        start = 1 if expected == 4 else 2 if expected == 3 else 0
        for i, (length, holes) in enumerate(pairs, start):
            count += 1
            calculated = (int(holes)-1)*pitches[i]+2*ends[i]
            if Decimal(length.replace(',', '')) != calculated:
                errors.append(f'HG{sizes[i]} standard L({holes}): printed {length}, Eq.2.1 {calculated}')
    stainless = re.findall(r'HGR15/HGR20/HGR25 of stainless steel is supplied with the maximum length of (\d+)mm', text)
    if len(stainless) != 1:
        raise ValueError('Missing or duplicate stainless length limit')
    count += 1
    if Decimal(stainless[0]) != Decimal(params['max_len_stainless']):
        errors.append('Stainless maximum length differs from retained limit')
    return count, errors


if __name__ == '__main__':
    family = sys.argv[2] if len(sys.argv) > 2 else "HGH"
    text = Path(sys.argv[1]).read_text()
    if family == "LENGTHS":
        count, errors = audit_rail_lengths(text)
    else:
        count, errors = audit_bottom_rail(text) if family == "HGRT" else audit(text, family)
    print(f'{family} source table: {count} source comparisons; {len(errors)} differences')
    for error in errors:
        print(error)
    sys.exit(bool(errors))
