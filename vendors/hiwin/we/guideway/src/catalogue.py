"""Independent WE ordering-code reader, using printed catalogue tables only."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'


def read(name):
    with (DATA / (name + '.csv')).open(newline='') as stream:
        return list(csv.DictReader(stream))


BLOCKS = {r['model']: r for name in ('square', 'flange') for r in read(name)}
BOTTOM = {int(re.search(r'\d+', r['model'])[0]): r for r in read('bottom')}
LENGTHS = {int(r['size']): r for r in read('lengths')}
PROTECTION = {int(r['size']): r for r in read('protection')}
SIZE = r'(?P<size>17|21|27|35|50)'
PRECISION = r'(?P<accuracy>SP|UP|C|H|P)'
PRELOAD = r'(?P<preload>Z0|ZA|ZB)'
BLOCK = r'WE(?P<shape>H|W)' + SIZE + r'C(?P<mount>A|C)(?P<special_block>E?)'
RAIL = r'WER' + SIZE + r'(?P<rail_mount>R|T)(?P<length>[0-9]+)(?P<special_rail>E?)' + PRECISION
ASSEMBLY = BLOCK + r'(?P<count>[1-9][0-9]*)(?P<rail_mount>R|T)(?P<length>[0-9]+)(?P<special_rail>E?)' + PRELOAD + PRECISION + r'(?P<matched>[IVXLCDM]+)?'


@dataclass(frozen=True)
class Part:
    code: str
    kind: str
    size: int
    spec: dict
    fields: dict
    options: tuple
    length: int = 0
    stations: int = 0
    end: float = 0


def matched_rails(symbol):
    """p.62: canonical Roman numerals of I, V and X; a single rail has no symbol.

    No maximum number of matched rails is printed. M is refused because it is
    the stainless steel letter of the HG, QH and EG codes, which p.62 does not
    list for WE; L, C and D (50 rails and more) are refused with it.
    """
    if not symbol:
        return 1
    if 'M' in symbol:
        raise ValueError('p.62: WE has no material letter M (stainless steel)')
    if not re.fullmatch(r'X{0,3}(IX|IV|V?I{0,3})', symbol):
        raise ValueError('p.62: matched rails require a canonical Roman numeral')
    values = dict(I=1, V=5, X=10)
    total = sum(-values[c] if i + 1 < len(symbol) and values[c] < values[symbol[i + 1]]
                else values[c] for i, c in enumerate(symbol))
    if total == 1:
        raise ValueError('p.62: a single matched rail uses no symbol, not I')
    return total


def rail_layout(size, length):
    """Equal end distances, Eq. 2.3; two transverse holes at each station."""
    row = LENGTHS[size]
    pitch, standard_end = int(row['P']), int(row['E'])
    if not 100 <= length <= int(row['max_length']):
        raise ValueError('pp.63,72: rail length must be 100 to 4000 mm')
    if (length - 2 * standard_end) % pitch == 0:
        count = (length - 2 * standard_end) // pitch + 1
        end = standard_end
    else:
        count = (length - 1) // pitch + 1
        end = (length - (count - 1) * pitch) / 2
    if not 0 < end <= pitch / 2:
        raise ValueError('p.72 Eq.2.3: end distance must be positive and at most half the pitch')
    return count, end


def rail_holes_fit(size, end, mounting):
    """Strictly contain nominal holes within the selected equal-end envelope.

    This is a geometric fit condition, not a new catalog minimum E. A layout
    that fails needs a custom end arrangement agreed with the manufacturer.
    """
    if mounting == 'R':
        diameter = float(BLOCKS['WEH' + str(size) + 'CA']['D'])
    else:
        diameter = float(re.match(r'M([0-9.]+)', BOTTOM[size]['S'])[1])
    return end > diameter / 2


def parse(code, **opts):
    code = code.strip().upper()
    pieces = code.split('+')
    base, options = pieces[0], tuple(pieces[1:])
    if len(set(options)) != len(options) or any(o not in ('ZZ', 'KK', 'DD', 'RC') for o in options):
        raise ValueError('p.62: options are ZZ, KK, DD and RC, without repetition')
    if len(set(options) & {'ZZ', 'KK', 'DD'}) > 1:
        raise ValueError('p.62: choose one dust-protection option')
    kind = None
    for candidate, pattern in [('rail', RAIL), ('block', BLOCK + PRELOAD + PRECISION), ('assembly', ASSEMBLY)]:
        match = re.fullmatch(pattern, base)
        if match:
            kind, fields = candidate, match.groupdict()
            break
    if kind is None:
        raise ValueError('p.62: expected WE block, rail or non-interchangeable assembly grammar; sizes 17,21,27,35,50')
    if kind == 'assembly':
        matched_rails(fields['matched'])
    if kind == 'block' and 'RC' in options:
        raise ValueError('p.62: RC reinforced caps belong to rails or assemblies, not standalone blocks')
    size = int(fields['size'])
    if fields.get('special_block') or fields.get('special_rail'):
        raise ValueError('p.62: special E parts require a customer drawing; standard dimensions cannot define them')
    if kind != 'assembly' and fields['accuracy'] in ('SP', 'UP'):
        raise ValueError('p.62: interchangeable parts support accuracy C, H or P only')
    if kind == 'block' and fields['preload'] == 'ZB':
        raise ValueError('p.62: interchangeable blocks support preload Z0 or ZA only')
    if kind == 'rail' and any(o != 'RC' for o in options):
        raise ValueError('p.62: rail options allow RC only; seals belong to blocks')
    if kind != 'rail':
        model = 'WE' + fields['shape'] + str(size) + 'C' + fields['mount']
        if model not in BLOCKS:
            raise ValueError('pp.73-74: square blocks use CA; flange blocks use CC')
        spec = BLOCKS[model]
    else:
        spec = BOTTOM[size] if fields['rail_mount'] == 'T' else BLOCKS['WEH' + str(size) + 'CA']
    length_text = fields.get('length', '')
    if length_text and (len(length_text) > 4 or length_text.startswith('0')):
        raise ValueError('pp.63,72: rail length must be 100 to 4000 mm, without leading zeros')
    length = int(length_text or 0)
    stations, end = rail_layout(size, length) if length else (0, 0)
    if length and not rail_holes_fit(size, end, fields['rail_mount']):
        raise ValueError('pp.72-75: selected equal-end layout intersects a nominal mounting hole; custom end distances require HIWIN agreement')
    # Match the recipe reader before converting user-controlled decimal text.
    # Even the shortest block cannot fit 1000 times on a 4000 mm rail.
    if kind == 'assembly' and len(fields['count']) > 3:
        raise ValueError('p.73/74: block envelopes cannot fit on this rail length')
    if kind == 'assembly' and int(fields['count']) * float(spec['L']) > length:
        raise ValueError('p.73/74: block envelopes cannot fit on this rail length')
    if kind != 'rail':
        spec = dict(spec)
        protection = next((o for o in options if o in ('ZZ', 'KK', 'DD')), 'SS')
        spec['L'] = PROTECTION[size][protection]
        spec['L_max'] = PROTECTION[size][protection + '_max']
        spec['length_source'] = 'S1'
        spec['length_page'] = '69'
    if kind == 'assembly' and int(fields['count']) * float(spec['L_max']) > length:
        raise ValueError('p.69: maximum protected block envelopes cannot fit on this rail length')
    if kind == 'assembly':
        count = int(fields['count'])
        if count * float(spec['L']) + (count - 1) * float(spec['G']) > length:
            raise ValueError('pp.69,73-74: the blocks with their grease fittings G between them do not fit on this rail length')
    return Part(code, kind, size, spec, fields, options, length, stations, end)
