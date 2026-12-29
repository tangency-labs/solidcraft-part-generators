"""Compare CSV cells with positioned PDF text, without reading design tables."""
import argparse
import csv
from functools import lru_cache
from decimal import Decimal, InvalidOperation
import hashlib
import os
from pathlib import Path
import re
import sys
import tomllib
from urllib.request import urlopen
from urllib.error import HTTPError

TOOL_VERSION = "2"
UNAVAILABLE = 3


def normalize(value):
    value = re.sub(r'\s+', '', str(value)).replace('×', 'x').replace('–', '-')
    try:
        return Decimal(value)
    except InvalidOperation:
        return value


# ISO 261 coarse pitches (mm) for the metric sizes catalogs print with a pitch.
ISO_COARSE = {'1': '0.25', '1.2': '0.25', '1.4': '0.3', '1.6': '0.35', '2': '0.4', '2.5': '0.45',
              '3': '0.5', '4': '0.7', '5': '0.8', '6': '1', '8': '1.25', '10': '1.5', '12': '1.75',
              '14': '2', '16': '2', '18': '2.5', '20': '2.5', '22': '2.5', '24': '3', '27': '3',
              '30': '3.5', '33': '3.5', '36': '4'}
THOUSANDS = re.compile(r'\d{1,3}(?:,\d{3})+(?:\.\d+)?')
POWER_OF_TEN = re.compile(r'(\d+(?:\.\d+)?)[xX]10\^(-?\d+)')
COARSE = re.compile(r'M(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)P?')


def _shown(path, root):
    """The path as printed: relative to the repository when inside it."""
    try:
        return path.relative_to(root)
    except ValueError:
        return path


# ASCII catalog ranges and the S35 tilde glyph decoded by pypdf's positioned extraction.
RANGE = re.compile(r'([0-9]+(?:\.[0-9]+)?)[~Œ-]([0-9]+(?:\.[0-9]+)?)')


def range_values(value, separator=None):
    """Read two ordered decimal endpoints, with no scalar fallback."""
    pattern = RANGE if separator is None else re.compile(
        r'([0-9]+(?:\.[0-9]+)?)' + re.escape(separator) + r'([0-9]+(?:\.[0-9]+)?)')
    match = pattern.fullmatch(re.sub(r'\s+', '', str(value)))
    if not match or Decimal(match[1]) > Decimal(match[2]):
        return ('invalid range', str(value))
    return [Decimal(match[1]), Decimal(match[2])]


def length_set(value, separator):
    """An exact nonempty set of numeric lengths; never discard bad or duplicate entries."""
    parts = str(value).split(separator)
    if any(not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', p.strip()) for p in parts):
        return ('invalid length set', str(value))
    numbers = [Decimal(p.strip()) for p in parts]
    if len(set(numbers)) != len(numbers):
        return ('duplicate length', str(value))
    return frozenset(numbers)


def alternative_values(value, separator=None):
    """Read an ordered pair of numbers or literal labels, retaining duplicates."""
    atom = r'(?:[+-]?[0-9]+(?:\.[0-9]+)?|[A-Za-z][A-Za-z0-9.]*)'
    pattern = (rf'({atom}) \(({atom})\)' if separator is None
               else rf'({atom}){re.escape(separator)}({atom})')
    match = re.fullmatch(pattern, str(value))
    if not match:
        return ('invalid alternatives', str(value))
    return [Decimal(part) if re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?', part)
            else part for part in match.groups()]


def printed_value(value, rule):
    """Accept exactly one declared notation, preserving feature distinctions."""
    if 'csv_range' in rule:
        return range_values(value)
    if 'literal_prefix' in rule or 'literal_suffix' in rule:
        value = str(value).strip()
        for name in ('literal_prefix', 'literal_suffix'):
            if name not in rule:
                continue
            literal = rule[name]
            if not isinstance(literal, str) or not literal:
                raise ValueError(f'{name} must be a nonempty literal')
            if name == 'literal_prefix' and value.startswith(literal):
                value = value[len(literal):]
            elif name == 'literal_suffix' and value.endswith(literal):
                value = value[:-len(literal)]
            else:
                return ('unexpected literal', value)
        if not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?', value.strip()):
            return ('expected numeric literal', value)
        return normalize(value)
    if rule.get('list_values'):
        separator = rule.get('list_separator', '|')
        if not isinstance(separator, str) or not separator:
            raise ValueError('list_separator must be a nonempty literal separator')
        return length_set(value, separator)
    if 'range_part' in rule:
        if rule['range_part'] not in ('min', 'max'):
            raise ValueError('range_part must be min or max')
        match = RANGE.fullmatch(re.sub(r'\s+', '', str(value)))
        if not match or Decimal(match[1]) > Decimal(match[2]):
            return ('invalid range', str(value))
        return Decimal(match[1 if rule['range_part'] == 'min' else 2])
    value = re.sub(r'\s+', '', str(value)).replace('×', 'x')
    if rule.get('empty_dash') and value == ('-' if rule['empty_dash'] is True else rule['empty_dash']):
        return ''
    if rule.get('negate'):
        number = normalize(value)
        if not isinstance(number, Decimal) or number > 0:
            return ('expected nonpositive number', value)
        return -number
    if rule.get('thousands') and THOUSANDS.fullmatch(value):
        value = value.replace(',', '')
    if rule.get('power_of_ten'):
        # "0.742x10^4" (a raised exponent, see extract) is exactly 7420: the
        # mantissa's printed digits are kept, never rounded.
        m = POWER_OF_TEN.fullmatch(value)
        if not m:
            return ('unexpected notation', value)
        return Decimal(m.group(1)).scaleb(int(m.group(2)))
    if rule.get('coarse_pitch'):
        # "M5 x 0.8P" is the size M5 only when 0.8 is M5's ISO coarse pitch; a fine
        # pitch stays a different value.
        m = COARSE.fullmatch(value)
        if not m:
            return ('unexpected notation', value)
        size = format(normalize(m.group(1)).normalize(), 'f')
        if ISO_COARSE.get(size) is None or normalize(m.group(2)) != normalize(ISO_COARSE[size]):
            return ('not the coarse pitch', value)
        return normalize('M' + size)
    if rule.get('parenthetical_maximum'):
        # The leading dimension excludes the separately printed maximum with seals.
        match = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)\([0-9]+(?:\.[0-9]+)?\)', value)
        if not match:
            return ('unexpected notation', value)
        return normalize(match[1])
    prefixes = rule.get('strip_prefix', [])
    if rule.get('thread'):
        prefixes = [rule['thread']]
    if len(prefixes) > 1 or (rule.get('thread') and rule.get('strip_prefix')):
        raise ValueError('a column rule must accept exactly one notation')
    if prefixes:
        prefix = prefixes[0]
        if not prefix or not value.startswith(prefix):
            return ('unexpected notation', value)
        return normalize(value[len(prefix):])
    return normalize(value)


def data_hash(gen):
    digest = hashlib.sha256()
    for path in sorted([gen/'table-check.toml', *gen.glob('data/*.csv')]):
        name = path.relative_to(gen).as_posix().encode()
        data = path.read_bytes()
        digest.update(len(name).to_bytes(8, 'big') + name)
        digest.update(len(data).to_bytes(8, 'big') + data)
    return digest.hexdigest()


def source_hashes(gen):
    sources = {s['id']: s for s in tomllib.loads((gen/'sources.toml').read_text())['source']}
    config = tomllib.loads((gen/'table-check.toml').read_text())
    return {sid: sources[sid]['sha256'] for sid in sorted({t['source'] for t in config['table']})}


def write_pass(gen):
    import json
    lines = [f'tool_version = "{TOOL_VERSION}"', f'data_sha256 = "{data_hash(gen)}"', '', '[catalogs]']
    lines += [f'{json.dumps(k)} = {json.dumps(v)}' for k, v in source_hashes(gen).items()]
    (gen/'table-check.pass').write_text('\n'.join(lines) + '\n')


def verify(gen):
    try:
        record = tomllib.loads((gen/'table-check.pass').read_text())
        return (record['data_sha256'] == data_hash(gen)
                and record['catalogs'] == source_hashes(gen)
                and record['tool_version'] == TOOL_VERSION)
    except (OSError, ValueError, KeyError):
        return False


def check_edition(path, expected):
    if not re.fullmatch('[0-9a-f]{64}', expected) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('edition mismatch')


def _legacy_extract(page):
    """Return text origins in page space, including the current transformation."""
    # Flush each positioned text run separately; pypdf otherwise combines an
    # entire row at its first origin. This changes only an in-memory page copy.
    from copy import copy
    from pypdf.generic import ContentStream, NameObject
    page = copy(page)
    content = ContentStream(page.get_contents(), page.pdf)
    operations = []
    for operands, operator in content.operations:
        if operator in {b'Tm', b'Td', b'TD'}:
            operations.append(([], b'ET'))
        operations.append((operands, operator))
        if operator in {b'Tm', b'Td', b'TD', b'Tj', b'TJ'}:
            operations.append(([], b'ET'))
    content.operations = operations
    page[NameObject('/Contents')] = content
    cells = []
    def visit(text, cm, tm, font, size):
        if text.strip():
            x, y = tm[4], tm[5]
            cells.append((cm[0]*x + cm[2]*y + cm[4],
                          cm[1]*x + cm[3]*y + cm[5], text.strip()))
    page.extract_text(visitor_text=visit)
    merged = []
    for x, y, text in cells:
        if merged:
            px, py, previous = merged[-1]
            if 0 < py-y < 2 and 0 < x-px < 8 and re.fullmatch(r'[0-9RBPYn]|Max', text) and re.fullmatch(r'[A-Za-z]', previous):
                merged[-1] = (px, py, previous+text)
                continue
        merged.append((x, y, text))
    return merged


def merged_cell_candidates(candidates, row_y, boundaries):
    """Use printed horizontal rules; refuse crossing a ruled cell boundary."""
    levels = sorted(set(boundaries))
    below = [v for v in levels if v <= row_y]
    above = [v for v in levels if v > row_y]
    if not below or not above:
        raise ValueError('merged cell has no enclosing horizontal rules')
    return [c for c in candidates if below[-1] <= c[1] < above[0]]


@lru_cache(maxsize=None)
def table_rules(path, page_index):
    """Horizontal painted paths in the same bottom-left coordinates as text."""
    from runtime.proof.pdfvec import page_paths
    from pypdf import PdfReader
    page = PdfReader(path).pages[page_index]
    height = float(page.mediabox.height)
    x0, y0 = float(page.mediabox.left), float(page.mediabox.bottom)
    lines = []
    for drawing in page_paths(path, page_index):
        for item in drawing['items']:
            if item[0] == 'l':
                a, b = item[1:]
                if abs(a[1] - b[1]) < 0.2 and abs(a[0] - b[0]) > 1:
                    lines.append((min(a[0], b[0])+x0, max(a[0], b[0])+x0,
                                  height-a[1]+y0))
    return tuple(lines)


@lru_cache(maxsize=None)
def table_vertical_rules(path, page_index):
    """Vertical painted paths, used to bound a header's drawn column."""
    from runtime.proof.pdfvec import page_paths
    from pypdf import PdfReader
    page = PdfReader(path).pages[page_index]
    height = float(page.mediabox.height)
    x0, y0 = float(page.mediabox.left), float(page.mediabox.bottom)
    lines = []
    for drawing in page_paths(path, page_index):
        for item in drawing['items']:
            if item[0] == 'l':
                a, b = item[1:]
                if abs(a[0] - b[0]) < 0.2 and abs(a[1] - b[1]) > 1:
                    lines.append((a[0]+x0, height-max(a[1], b[1])+y0,
                                  height-min(a[1], b[1])+y0))
    return tuple(lines)


def extract(page):
    """Preserve run origins, splitting only runs with geometric cell gaps.

    Glyph advances are in text space; matrices then place them in page space.
    Superscripts are represented explicitly as ^digits, never silently discarded.
    """
    from pypdf._cmap import get_encoding
    legacy = _legacy_extract(page)
    fonts = page['/Resources'].get('/Font', {})
    fonts = fonts.get_object() if hasattr(fonts, 'get_object') else fonts
    resources = page['/Resources']
    resource_stack = []
    state = dict(font=None, size=12., tc=0., tw=0., scale=1., rise=0.)
    stack, runs, fragments = [], [], []
    offset = 0.
    epoch = 0

    def width(font, code):
        if '/DescendantFonts' in font:
            cid = font['/DescendantFonts'][0].get_object()
            widths = cid.get('/W', [])
            i = 0
            while i < len(widths):
                first, entry = int(widths[i]), widths[i+1]
                if isinstance(entry, list):
                    if first <= code < first + len(entry):
                        return float(entry[code-first])
                    i += 2
                else:
                    if first <= code <= int(entry):
                        return float(widths[i+2])
                    i += 3
            return float(cid.get('/DW', 1000))
        widths = font.get('/Widths', [])
        index = code - int(font.get('/FirstChar', 0))
        if 0 <= index < len(widths):
            return float(widths[index])
        return float(font.get('/FontDescriptor', {}).get('/MissingWidth', 500))

    def visit(op, args, cm, tm):
        nonlocal offset, state, resources, fonts, epoch
        if op == b'Do':
            resource_stack.append((resources, fonts, state.copy(), offset))
            obj = resources.get('/XObject', {}).get(args[0])
            if obj is not None:
                resources = obj.get_object().get('/Resources', resources)
                fonts = resources.get('/Font', {})
                if hasattr(fonts, 'get_object'):
                    fonts = fonts.get_object()
        if op == b'q':
            stack.append(state.copy())
        elif op == b'Q' and stack:
            state = stack.pop()
        elif op == b'Tf':
            state.update(font=fonts[args[0]].get_object(), size=float(args[1]))
        elif op in (b'Tc', b'Tw', b'Tz', b'Ts'):
            key = {b'Tc':'tc', b'Tw':'tw', b'Tz':'scale', b'Ts':'rise'}[op]
            state[key] = float(args[0]) / (100 if op == b'Tz' else 1)
        if op in (b'BT', b'Tm', b'Td', b'TD', b'T*', b"'", b'"'):
            offset = 0.
            epoch += 1
        if op not in (b'Tj', b'TJ') or state['font'] is None:
            return
        font, size = state['font'], state['size']
        encoding, mapping = get_encoding(font)
        glyphs = []
        items = args[0] if op == b'TJ' else [args[0]]
        for item in items:
            if isinstance(item, (int, float)):
                offset -= float(item) * size * state['scale'] / 1000
                continue
            raw = item.original_bytes if hasattr(item, 'original_bytes') else bytes(item)
            step = 2 if '/DescendantFonts' in font and isinstance(encoding, str) and 'utf-16' in encoding else 1
            for i in range(0, len(raw), step):
                part = raw[i:i+step]
                code = int.from_bytes(part, 'big')
                char = (encoding.get(code, chr(code)) if isinstance(encoding, dict)
                        else part.decode(encoding, errors='replace'))
                char = mapping.get(char, char)
                x = tm[0]*offset + tm[2]*state['rise'] + tm[4]
                y = tm[1]*offset + tm[3]*state['rise'] + tm[5]
                advance = width(font, code) * size / 1000 * state['scale']
                glyphs.append((cm[0]*x+cm[2]*y+cm[4], cm[1]*x+cm[3]*y+cm[5], char, offset, advance, cm[0]*tm[0]*advance+cm[2]*tm[1]*advance))
                offset += advance + (state['tc'] + (state['tw'] if code == 32 else 0)) * state['scale']
        run_size = size * (abs(tm[0]*cm[0]+tm[1]*cm[2]) or 1)
        origin = (cm[0]*tm[4]+cm[2]*tm[5]+cm[4], cm[1]*tm[4]+cm[3]*tm[5]+cm[5])
        if glyphs:
            fragments.append((glyphs.copy(), run_size, epoch, origin, abs(state["scale"])))
        if (runs and runs[-1][2] == epoch and runs[-1][1] == run_size
                and runs[-1][3] == origin
                and (len(glyphs) == 1 or
                     (''.join(g[2] for g in glyphs).strip() == '10'
                      and ''.join(g[2] for g in runs[-1][0]).rstrip().endswith(('x', '×'))))):
            runs[-1][0].extend(glyphs)
        elif glyphs:
            runs.append((glyphs.copy(), run_size, epoch, origin, abs(state["scale"])))
    def after(op, args, cm, tm):
        nonlocal resources, fonts, state, offset
        if op == b'Do':
            resources, fonts, state, offset = resource_stack.pop()
    page.extract_text(visitor_operand_before=visit, visitor_operand_after=after)
    # Broaden fragment joining only for cursor-driven shows actually drawn
    # out of order. Ordinary headers and descriptions retain legacy grouping.
    groups = []
    for run in fragments:
        if groups and groups[-1][-1][1:] == run[1:]:
            groups[-1].append(run)
        else:
            groups.append([run])
    for group in groups:
        glyphs = [g for run in group for g in run[0]]
        if (len(group) > 1
                and re.fullmatch(r'[0-9.\s~Œ+−–-]+', ''.join(g[2] for g in glyphs))
                and all(abs(g[1]-glyphs[0][1]) < .2 for g in glyphs)
                and any(b[0] < a[0] for a, b in zip(glyphs, glyphs[1:]))):
            key = group[0][1:]
            indices = [i for i, run in enumerate(runs) if run[1:] == key]
            if indices:
                runs[indices[0]:indices[-1]+1] = [(glyphs, *key)]
    positioned = []
    for glyphs, size, _, origin, scale in runs:
        # Consecutive shows advance the text cursor even when pypdf reports
        # the unchanged text matrix to visitors. Match their legacy fragments
        # in stream order before replacing them with positioned text.
        text = re.sub(r'\s+', '', ''.join(g[2] for g in glyphs))
        hits = [i for i,(x,y,t) in enumerate(legacy)
                if abs(x-origin[0])<.2 and abs(y-origin[1])<.2]
        if len(hits)>1 and hits == list(range(hits[0], hits[-1]+1)):
            joined = re.sub(r'\s+', '', ''.join(legacy[i][2] for i in hits))
            # Keep the visitor's decoding (including edition-specific glyphs)
            # when it supplies exactly one character per positioned glyph.
            decoded = ''.join(legacy[i][2] for i in hits)
            peers = [r for r in runs if r[3] == origin]
            if (len(peers) == 1 and len(decoded) == len(glyphs)
                    and any(b[0] < a[0] for a, b in zip(glyphs, glyphs[1:]))):
                glyphs = [(*g[:2], char, *g[3:]) for g, char in zip(glyphs, decoded)]
                text = re.sub(r'\s+', '', decoded)
            if joined == text:
                legacy[hits[0]:hits[-1]+1] = [(origin[0], origin[1], ''.join(g[2] for g in glyphs).strip())]
        parts = []
        horizontal = all(abs(g[1]-glyphs[0][1])<.2 for g in glyphs)
        ordered = sorted(glyphs, key=lambda g:g[0]) if horizontal else glyphs
        for glyph in ordered:
            if parts and (glyph[0]-parts[-1][-1][0]-abs(parts[-1][-1][5]) if horizontal else glyph[3]-parts[-1][-1][3]-parts[-1][-1][4]) > size * scale * .6:
                parts.append([])
            if not parts:
                parts.append([])
            parts[-1].append(glyph)
        positioned.append((parts, size, origin))
        if horizontal and ordered != glyphs:
            hits = [i for i,(x,y,t) in enumerate(legacy)
                    if abs(x-origin[0])<.2 and abs(y-origin[1])<.2
                    and re.sub(r'\s+', '', t) == text]
            if len(hits) == 1:
                legacy[hits[0]] = (ordered[0][0], ordered[0][1], ''.join(g[2] for g in ordered).strip())
                positioned[-1] = (parts, size, ordered[0][:2])
    runs = positioned
    for parts, size, origin in runs:
        if len(parts)<2:
            continue
        if not ''.join(g[2] for p in parts for g in p).strip():
            # A run of spaces places no cell; pypdf drops it from the
            # legacy cells, so there is nothing to split.
            continue
        x,y = origin
        hits = [i for i,(cx,cy,t) in enumerate(legacy) if abs(cx-x)<.2 and abs(cy-y)<.2]
        if len(hits) > 1:
            # Overprinted runs may share an origin. Match the complete decoded
            # run, allowing only whitespace inserted by pypdf's gap detection.
            text = re.sub(r'\s+', '', ''.join(g[2] for p in parts for g in p))
            hits = [i for i in hits if re.sub(r'\s+', '', legacy[i][2]) == text]
        if len(hits)!=1:
            raise ValueError('cannot locate joined text run at its origin')
        legacy[hits[0]:hits[0]+1] = [(p[0][0],p[0][1],''.join(g[2] for g in p).strip()) for p in parts
                                    if ''.join(g[2] for g in p).strip()]
    # Attach a raised, smaller numeric run at the preceding cell's right edge.
    for parts, size, origin in runs:
        if len(parts) != 1:
            continue
        part = parts[0]
        text = ''.join(g[2] for g in part).strip()
        if not re.fullmatch(r'[0-9]+', text):
            continue
        x, y = part[0][:2]
        for base_parts, base_size, _ in runs:
            for base in base_parts:
                end = base[-1]
                if (size < base_size * .9 and 0 < y-base[0][1] < base_size
                        and abs(x-(end[0]+end[5])) < base_size*.6):
                    targets = [i for i, (cx, cy, t) in enumerate(legacy)
                               if abs(cx-base[0][0])<.2 and abs(cy-base[0][1])<.2]
                    supers = [i for i, (cx, cy, t) in enumerate(legacy)
                              if abs(cx-x)<.2 and abs(cy-y)<.2 and t == text]
                    if len(targets) == len(supers) == 1:
                        i = targets[0]
                        legacy[i] = (*legacy[i][:2], legacy[i][2]+'^'+text)
                        legacy.pop(supers[0])
    return legacy


def table_rows(cells, spec, rules=(), vertical_rules=()):
    """Find headers, split columns at midpoints, and assign shared cells by proximity.

    Regions bound a table before optional transposition (x, y) -> (y, -x).
    Header/body bands then use those coordinates; body_x bounds value origins
    without excluding model keys. Row filters partition repeated CSV tables.
    A map can bound the header and body bands to disambiguate drawing labels.
    Shared values are bounded by the midpoint between neighboring model rows.
    """
    if 'region' in spec:
        x0, y0, x1, y1 = spec['region']
        cells = [(x, y, t) for x, y, t in cells if x0 <= x <= x1 and y0 <= y <= y1]
    shared_keys = [column for column, rule in spec.get('rules', {}).items()
                   if 'shared_key' in rule]
    for column in shared_keys:
        if (spec['rules'][column] != {'shared_key': 'space'}
                or column not in spec.get('merged_columns', [])):
            raise ValueError('shared_key requires space, merged_columns, and no other notation rules')
    multiline = [column for column, rule in spec.get('rules', {}).items() if rule.get('multiline')]
    if spec.get('transpose') and (spec.get('merged_columns') or multiline):
        raise ValueError('merged_columns requires an untransposed table')
    if spec.get('transpose'):
        cells = [(y, -x, t) for x, y, t in cells]
    headers = dict(spec['columns'])
    # Explicit position bands use independent names even when glyphs collide.
    positional = spec.get('header_x', {})
    for column in positional:
        headers[column] = '@' + column
    low, high = spec.get('header_y', [-1e9, 1e9])
    centers = {}
    header_ys = []
    for header in set(headers.values()) | set(spec.get('anchors', [])) | {spec.get('key_header', 'Model No.')}:
        band = positional.get(header[1:]) if header.startswith('@') else None
        hits = [(x, y) for x, y, text in cells
                if (spec.get('header_bands', {}).get(header, [low, high])[0] <= y <= spec.get('header_bands', {}).get(header, [low, high])[1] or (header == spec.get('key_header', 'Model No.') and header not in spec.get('header_bands', {}))) and ((band[0] <= x < band[1]) if band else normalize(text) == normalize(header))]
        if len(hits) != 1:
            raise ValueError(f'header {header!r}: expected one origin, found {len(hits)}; set header_y')
        centers[header] = hits[0][0]
        header_ys.append(hits[0][1])
    ordered = sorted(centers, key=centers.get)
    spans = {}
    for i, name in enumerate(ordered):
        spans[name] = ((centers[ordered[i-1]] + centers[name])/2 if i else -1e9,
                       (centers[name] + centers[ordered[i+1]])/2 if i+1 < len(ordered) else 1e9)
    body_low, body_high = spec.get('body_y', [-1e9, min(header_ys)])
    body = [(x, y, t) for x, y, t in cells if body_low <= y < body_high]
    key_left, key_right = spec.get('key_x', spans[spec.get('key_header', 'Model No.')])
    keys = [(y, t) for x, y, t in body if key_left <= x < key_right
            and re.fullmatch(spec['row_pattern'], re.sub(r'\s+', '', t))]
    prefix = spec.get('key_strip_prefix', '')
    keys = [(y, t) for y, t in keys if not prefix or re.sub(r'\s+', '', t).startswith(prefix)]
    keys = [(y, re.sub(r'\s+', '', key)[len(prefix):]) for y, key in keys]
    if not keys:
        raise ValueError('no model rows found')
    result = {}
    for y, key in keys:
        if key in result:
            raise ValueError(f'duplicate model row {key}')
        result[key] = {}
        for column, header in headers.items():
            left, right = spans[header]
            candidates = [(abs(cy-y), cy, x, text) for x, cy, text in body if left <= x < right
                          and spec.get("body_x", [-1e9, 1e9])[0] <= x <= spec.get("body_x", [-1e9, 1e9])[1]]
            if not candidates:
                raise ValueError(f'{key}: missing printed column {header}')
            if column in spec.get('merged_columns', []) or column in multiline:
                # Body text locates the column interior even when its header
                # overhangs a neighboring cell. Use an observed origin (the
                # median), never a midpoint that could fall in a text gap.
                origins = sorted({x for d, cy, x, text in candidates})
                # Prefer body origins inside the drawn column containing the
                # header. Midpoint spans can also contain adjacent wrapped text.
                # If no body origin is there, retain the body-based fallback for
                # headers that overhang their own column's left rule.
                walls = sorted({rx for rx, y0, y1 in vertical_rules
                                if y0 < y < y1})
                left_walls = [rx for rx in walls if rx < centers[header]]
                right_walls = [rx for rx in walls if rx > centers[header]]
                if left_walls and right_walls:
                    inside = [x for x in origins
                              if left_walls[-1] < x < right_walls[0]]
                    if inside:
                        origins = inside
                rule_x = origins[len(origins)//2]
                boundaries = [ry for x0, x1, ry in rules
                              if x0 < rule_x < x1]
                candidates = merged_cell_candidates(candidates, y, boundaries)
                if not candidates:
                    raise ValueError(f'{key}: empty ruled cell for {header}')
            if column in multiline:
                lines = {}
                for d, cy, x, text in candidates:
                    lines.setdefault(round(cy, 1), []).append((x, text))
                result[key][column] = ' '.join(''.join(t for x, t in sorted(lines[cy]))
                                                    for cy in sorted(lines, reverse=True))
                continue
            distance = min(d for d, cy, x, t in candidates)
            if distance > spec.get('shared_distance', 12):
                raise ValueError(f'{key}: no nearby cell for {header}')
            near = [(cy, x, t) for d, cy, x, t in candidates if abs(d-distance) < 0.1]
            lines = {}
            for cy, x, text in near:
                lines.setdefault(round(cy, 1), []).append((x, text))
            if column in shared_keys:
                # Only distinct positioned runs establish separate printed keys.
                # Whitespace inside one run never creates another key.
                if any(len({x for x, t in parts}) != len(parts)
                       for parts in lines.values()):
                    raise ValueError(f'{key}: ambiguous shared key origins for {header}')
                values = {' '.join(re.sub(r'\s+', '', t) for x, t in sorted(parts))
                          for parts in lines.values()}
            else:
                values = {''.join(t for x, t in sorted(parts)) for parts in lines.values()}
            if len(values) != 1:
                raise ValueError(f'{key}: ambiguous cell for {header}: {values}')
            result[key][column] = values.pop()
    return result


def compare(rows, printed, spec, generator, conflicts=()):
    failures = []
    for row in rows:
        if any(row.get(k) not in (v if isinstance(v, list) else [v]) for k, v in spec.get('row_filter', {}).items()):
            continue
        key = spec.get('key_template', '{model}').format_map(row)
        if str(spec.get('row_page', row.get('page', ''))) != str(row.get('page', '')):
            continue
        columns = spec['columns']
        if spec.get('label_column'):
            columns = [row[spec['label_column']]]
            if columns[0] not in spec['columns']:
                continue
        for column in columns:
            ours = spec.get('value_templates', {}).get(column, '{'+spec.get('value_column', column)+'}').format_map(row)
            actual = printed.get(key, {}).get(column, '<missing>')
            rule = spec.get('rules', {}).get(column, {})
            rule = rule.get('by_key', {}).get(key, rule)
            if 'shared_key' in rule:
                if rule != {'shared_key': 'space'}:
                    raise ValueError('shared_key requires space and no other notation rules')
                values = length_set(actual, ' ')
                if isinstance(values, frozenset) and normalize(ours) in values:
                    continue
                failures.append(f'{generator}, {spec["csv"]}, {key}, {column}, {ours}, {actual}, page {spec["page"]}')
                continue
            if 'csv_empty' in rule:
                sentinel = rule['csv_empty']
                dash = rule.get('empty_dash')
                if not isinstance(sentinel, str) or not sentinel or not dash:
                    raise ValueError('csv_empty requires a nonempty literal and empty_dash')
                if not (dash is True or isinstance(dash, str)):
                    raise ValueError('empty_dash must be true or a literal dash')
                # Both sides are literal: no normalization or conflict exemption.
                if ours == sentinel and actual == ('-' if dash is True else dash):
                    continue
                failures.append(f'{generator}, {spec["csv"]}, {key}, {column}, {ours}, {actual}, page {spec["page"]}')
                continue
            if 'printed_alternative' in rule:
                separator = rule.get('list_separator')
                if (rule['printed_alternative'] != '()'
                        or not isinstance(separator, str) or not separator
                        or any(c.isspace() for c in separator)):
                    raise ValueError('printed_alternative requires () and a nonempty list_separator without whitespace')
                expected = alternative_values(ours, separator)
                if isinstance(expected, list) and expected == alternative_values(actual):
                    continue
                failures.append(f'{generator}, {spec["csv"]}, {key}, {column}, {ours}, {actual}, page {spec["page"]}')
                continue
            if ours == '' and not (rule.get('empty_dash') or rule.get('list_values') or 'list_index' in rule or 'range_part' in rule or 'csv_range' in rule):
                continue
            expected = length_set(ours, "|") if rule.get("list_values") else normalize(ours)
            if 'csv_range' in rule:
                separator = rule['csv_range']
                if not isinstance(separator, str) or not separator or any(c.isspace() for c in separator):
                    raise ValueError('csv_range must be a nonempty literal separator without whitespace')
                if any(name != 'csv_range' for name in rule):
                    raise ValueError('csv_range must be the only notation rule')
                expected = range_values(ours, separator)
            if 'list_index' in rule:
                index, count = rule['list_index'], rule.get('list_count')
                if (type(index) is not int or type(count) is not int
                        or not 0 <= index < count):
                    raise ValueError('list_index requires a zero-based index and positive list_count')
                parts = ours.split('|')
                expected = (normalize(parts[index])
                            if len(parts) == count and isinstance(length_set(ours, '|'), frozenset)
                            else ('invalid list cardinality or elements', ours))
            if (not isinstance(expected, tuple) and expected == printed_value(actual, rule)):
                continue
            # Only a matching, cited conflict can exempt this exact pair of values.
            if any(c.get('model') == key and c.get('item') == column
                   and c.get('source') and c.get('page')
                   and {normalize(c.get('printed')), normalize(c.get('other'))}
                   == {normalize(ours), normalize(actual)} for c in conflicts):
                continue
            failures.append(f'{generator}, {spec["csv"]}, {key}, {column}, {ours}, {actual}, page {spec["page"]}')
    return failures


def cached_pdf(url, cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + '.pdf')
    if not path.exists():
        temporary = path.with_suffix('.part')
        with urlopen(url, timeout=90) as response, temporary.open('wb') as output:
            while chunk := response.read(1024*1024):
                output.write(chunk)
        temporary.replace(path)
    return path


def review_problem(gen):
    """Why review.toml does not carry an exemption with `reviewed = true`; None if it does.

    On top of the rules for the Reviewed level (runtime/provenance.py) the review names its author and agrees with every row.
    """
    from types import SimpleNamespace
    from runtime.provenance import review_problems
    try:
        problems = review_problems(SimpleNamespace(dir=gen))
        if problems is None:
            return 'no review.toml'
        review = tomllib.loads((gen/'review.toml').read_text())
        rows = review.get('row', [])
        names = [str(review.get(key) or '').strip().casefold() for key in ('reviewer', 'author')]
        if not all(names):
            problems.append('review.toml must name the reviewer and the author')
        elif names[0] == names[1] and 'the reviewer is the author' not in problems:
            problems.append('the reviewer is the author')
        if not rows or any(row.get('verdict') != 'agree' for row in rows):
            problems.append('the review does not agree with every row')
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as error:
        return f'review.toml or sources.toml cannot be read ({type(error).__name__}: {error})'
    return '; '.join(problems) or None


def coverage(gen, root):
    """Return an explicit exemption or a missing-map error for HIWIN only."""
    if not gen.is_relative_to(root/'vendors/hiwin'):
        return None
    identity = '.'.join(gen.relative_to(root/'vendors').parts)
    exemptions = tomllib.loads((root/'tools/table-check-exempt.toml').read_text()).get('exempt', [])
    for entry in exemptions:
        if entry['generator'] == identity:
            sources = tomllib.loads((gen/'sources.toml').read_text())['source']
            if not entry['reason'].strip() or entry['source'] not in {s['id'] for s in sources}:
                raise ValueError(f'{identity}: invalid table-check exemption')
            if entry.get('reviewed'):
                problem = review_problem(gen)
                if problem:
                    raise ValueError(f'{identity}: table-check exemption refused: {problem}')
            return f"{identity}: exempt ({entry['source']}): {entry['reason']}"
    if not (gen/'table-check.toml').exists():
        return f'{identity} has no table-check map: add one and run tools/table-check with the catalog'
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('generators', nargs='*')
    parser.add_argument('--cache', type=Path, default=Path(os.environ.get('TABLE_CHECK_CACHE', Path.home()/'.cache'/'solidcraft-table-check')))
    parser.add_argument('--pdf', action='append', default=[], metavar='URL=PATH', help='use a local copy of a source URL (repeatable)')
    parser.add_argument('--verify', action='store_true', help='verify committed pass records without PDFs')
    parser.add_argument('--coverage', action='store_true', help='report CSV column mapping coverage without PDFs')
    parser.add_argument('--strict', action='store_true', help='fail coverage reporting on unmapped columns')
    args = parser.parse_args(argv)
    if args.strict and not args.coverage:
        parser.error('--strict requires --coverage')
    if args.coverage and (args.verify or args.pdf):
        parser.error('--coverage cannot be combined with --verify or --pdf')
    root = Path(__file__).resolve().parents[1]
    generators = [root / g for g in args.generators] if args.generators else [p.parent for p in root.glob('vendors/*/*/*/generator.toml')]
    if args.coverage:
        from runtime.table_check_coverage import report
        return report(generators, root, args.strict)
    errors = []
    active = []
    for gen in generators:
        try:
            message = coverage(gen, root)
        except (ValueError, KeyError, OSError) as error:
            errors.append(str(error))
            continue
        if message:
            if ': exempt (' in message:
                print(message)
            else:
                errors.append(message)
        else:
            active.append(gen)
    generators = active
    if args.verify:
        stale = [g for g in generators if (g/'table-check.toml').exists() and not verify(g)]
        for gen in stale:
            print(f'{_shown(gen, root)}: run tools/table-check with the catalog', file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        return bool(stale or errors)
    pdfs = {}
    for entry in args.pdf:
        url, separator, path = entry.rpartition('=')
        if not separator:
            parser.error('--pdf requires URL=PATH')
        pdfs[url] = Path(path)
    try:
        from pypdf import PdfReader
    except ImportError:
        parser.exit(2, 'table-check requires pypdf (BSD-3-Clause)\n')
    readers, page_cells = {}, {}
    unavailable = set()
    for gen in generators:
        map_path = gen / 'table-check.toml'
        if not map_path.exists():
            print(f'{_shown(gen, root)}: no table-check map; skipped')
            continue
        sources = {s['id']: s for s in tomllib.loads((gen/'sources.toml').read_text())['source']}
        config = tomllib.loads(map_path.read_text())
        conflicts_path = gen/'data/conflicts.csv'
        conflicts = list(csv.DictReader(conflicts_path.open())) if conflicts_path.exists() else []
        before = len(errors)
        missing = False
        for spec in config['table']:
            try:
                source = sources[spec['source']]
                if source['url'] in unavailable:
                    missing = True
                    continue
                path = pdfs.get(source['url']) or cached_pdf(source['url'], args.cache)
                check_edition(path, source.get('sha256', ''))
                if path not in readers:
                    readers[path] = PdfReader(path)
                page_key = (path, spec['pdf_page'])
                if page_key not in page_cells:
                    page_cells[page_key] = extract(readers[path].pages[spec['pdf_page']-1])
                printed = table_rows(list(page_cells[page_key]), spec,
                                     table_rules(path, spec['pdf_page']-1) if spec.get('merged_columns') or any(
                                         r.get('multiline') for r in spec.get('rules', {}).values()) else (),
                                     table_vertical_rules(path, spec['pdf_page']-1) if spec.get('merged_columns') or any(
                                         r.get('multiline') for r in spec.get('rules', {}).values()) else ())
                with (gen/spec['csv']).open(newline='') as stream:
                    rows = list(csv.DictReader(stream))
                errors.extend(compare(rows, printed, spec, str(_shown(gen, root)), conflicts))
            except HTTPError as error:
                if error.code != 403:
                    errors.append(str(error))
                else:
                    message = f"catalog not available: {source['url']} (HTTP 403)"
                    print(message, file=sys.stderr)
                    unavailable.add(source['url'])
                    missing = True
            except (ValueError, KeyError, OSError, IndexError) as error:
                errors.append(f'{_shown(gen, root)}, {spec["csv"]}, page {spec["page"]}: {error}')
        if len(errors) == before and not missing:
            write_pass(gen)
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else UNAVAILABLE if unavailable else 0
