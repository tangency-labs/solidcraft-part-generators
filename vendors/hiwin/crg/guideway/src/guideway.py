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
with (DATA / 'installation.csv').open() as stream:
    INSTALLATION = {row['size']: row for row in csv.DictReader(stream)}
with (DATA / 'protection-lengths.csv').open() as stream:
    PROTECTION_LENGTHS = {(row['model'], row['protection']): row for row in csv.DictReader(stream)}
with (DATA / 'protection-thickness.csv').open() as stream:
    PROTECTION_THICKNESS = {row['size']: row for row in csv.DictReader(stream)}
with (DATA / 'corners.csv').open() as stream:
    CORNERS = {row['family']: row for row in csv.DictReader(stream)}
with (DATA / 'left-step.csv').open() as stream:
    LEFT_STEPS = {row['family']: row for row in csv.DictReader(stream)}
with (DATA / 'center-holes.csv').open() as stream:
    CENTER_HOLES = {row['model']: row for row in csv.DictReader(stream)}
@dataclass(frozen=True)
class Ordering:
    """Printed p.173 fields, before model availability is considered."""
    code: str
    kind: str
    size: str
    model: str = ''
    preload: str = ''
    accuracy: str = ''
    protection: str = 'SS'
    length: int = 0
    blocks: int = 0
    matched_rails: str = ''
    special_block: bool = False
    special_rail: bool = False
    cover_strip: bool = True


def ordering_error(code):
    """Identify the first broken printed field, without accepting a request.

    This diagnostic path never supplies defaults or repairs a code. The
    complete grammar below remains the authority for acceptance.
    """
    prefix = re.match(r'CRG([HLWR])([0-9]+)', code)
    if not prefix:
        return 'p.173: model prefix must be CRGH, CRGL, CRGW or CRGR followed by a size'
    family, size = prefix.groups()
    if size not in RAILS:
        return 'p.173: size must be 15, 20, 25, 30, 35, 45, 55 or 65'
    tail = code[prefix.end():]
    if family != 'R':
        model = re.match(r'(CA|HA|CC|HC)(E?)', tail)
        if not model:
            return 'p.173: load/mounting code must be CA/HA for square blocks or CC/HC for flange blocks'
        if 'CRG' + family + size + model[1] not in BLOCKS:
            return 'pp.183–185: block type, size and load/mounting combination is not tabulated'
        tail = tail[model.end():]
        assembly = re.match(r'([0-9]+)R([0-9]+)(E?)', tail)
        if assembly:
            if int(assembly[1]) == 0:
                return 'p.173: number of blocks per rail must be positive'
            if not 100 <= int(assembly[2]) <= 4000:
                return 'p.174: rail length must be 100–4000 mm'
            tail = tail[assembly.end():]
        elif re.match(r'[0-9]', tail):
            return 'p.173: assembly requires positive block count followed by R and rail length'
        preload = re.match(r'(Z0|ZA|ZB)', tail)
        if not preload:
            return 'p.173: preload code must be Z0, ZA or ZB (matched assemblies only)'
        tail = tail[preload.end():]
    else:
        rail = re.match(r'R([0-9]+)(E?)', tail)
        if not rail:
            return 'p.173: rail mounting code must be R followed by length in millimeters'
        if not 100 <= int(rail[1]) <= 4000:
            return 'p.174: rail length must be 100–4000 mm'
        tail = tail[rail.end():]
    precision = re.match(r'(SP|UP|H|P)', tail)
    if not precision or (family == 'R' and precision[1] not in ('H', 'P')):
        return 'p.173: accuracy must be H/P; SP/UP is for matched assemblies only'
    tail = tail[precision.end():]
    if family == 'R':
        if tail not in ('', '+CS'):
            return 'p.173: a rail code ends after the accuracy or with +CS'
    else:
        matched = re.match(r'[IVXLCDM]+', tail)
        if matched:
            tail = tail[matched.end():]
        if not tail.endswith('+CS'):
            return 'p.173: block and assembly codes must end in +CS (cover strip)'
        if tail not in ('+CS', '+ZZ+CS', '+KK+CS', '+DD+CS'):
            return 'p.173: protection must be omitted (standard), +ZZ, +KK or +DD before +CS'
    return 'p.173: unexpected or out-of-order fields; use the printed CRG model-number sequence'


def ordering(code):
    """Decode standard and special requests without claiming geometry exists.

    The 100–4000 mm range is printed on p.174. No end distance or hole
    count is inferred from a length: those require a separate rail policy.
    """
    code = code.strip().upper()
    sizes = r'(15|20|25|30|35|45|55|65)'
    rail = re.fullmatch(r'CRGR' + sizes + r'R([1-9][0-9]*)(E?)(H|P)(\+CS)?', code)
    if rail:
        size, length, special, accuracy, cover = rail.groups()
        length = int(length)
        if not 100 <= length <= 4000:
            raise ValueError('p.174: rail length must be 100–4000 mm')
        return Ordering(code, 'rail', size, accuracy=accuracy, length=length,
                        special_rail=bool(special), cover_strip=bool(cover))
    block = re.fullmatch(r'(CRG[HLW]' + sizes + r'(?:CA|HA|CC|HC))(E?)'
                         r'(?:(Z0|ZA|ZB)(H|P|SP|UP)|'
                         r'([1-9][0-9]*)R([1-9][0-9]*)(E?)(Z0|ZA|ZB)(H|P|SP|UP)([IVXLCDM]*))'
                         r'(?:\+(ZZ|KK|DD))?\+CS', code)
    if not block:
        raise ValueError(ordering_error(code))
    (model, size, special_block, preload, accuracy, count, length,
     special_rail, matched_preload, matched_accuracy, rails, protection) = block.groups()
    if model not in BLOCKS:
        raise ValueError('pp.183–185: block type, size and load/mounting combination is not tabulated')
    if count and rails == 'I':
        raise ValueError('p.173: a single rail has no numeral, as in the other HIWIN series: leave out the I')
    if count and not re.fullmatch(r'X{0,3}(?:IX|IV|V?I{0,3})', rails):
        raise ValueError('p.173: matched rails are counted with a Roman numeral of I, V and X, from II')
    if count:
        length = int(length)
        if not 100 <= length <= 4000:
            raise ValueError('p.174: rail length must be 100–4000 mm')
        return Ordering(code, 'assembly', size, model, matched_preload,
                        matched_accuracy, protection or 'SS', length, int(count),
                        rails or '', bool(special_block), bool(special_rail))
    if preload == 'ZB':
        raise ValueError('p.173: ZB preload is restricted to non-interchangeable matched assemblies')
    if accuracy in ('SP', 'UP'):
        raise ValueError('p.173: SP/UP accuracy is restricted to non-interchangeable matched assemblies')
    return Ordering(code, 'block', size, model, preload, accuracy,
                    protection or 'SS', special_block=bool(special_block))


@dataclass(frozen=True)
class Part:
    """An accepted, modeled code and the catalog rows it selects."""
    code: str
    kind: str
    size: str
    model: str = ''
    preload: str = ''
    accuracy: str = ''
    protection: str = 'SS'
    length: int = 0
    count: int = 1
    cover: bool = True
    special_rail: bool = False

    @property
    def spec(self):
        return BLOCKS[self.model] if self.model else RAILS[self.size]


def parse(code, **opts):
    request = ordering(code)
    if request.special_block:
        raise ValueError('p.173: E special block has no standard dimension table; not modeled')
    if request.special_rail:
        raise ValueError('p.173: E special rail has no standard dimension table; not modeled')
    if request.kind != 'block':
        standard_rail_layout(request)
    count = request.blocks or 1
    if count > 4:
        raise ValueError('p.173: assemblies are modeled with 1 to 4 blocks per rail')
    if request.kind == 'assembly':
        key = 'CRG' + request.size + request.model[-2], request.protection
        length = float(PROTECTION_LENGTHS[key]['L'])
        gap = float(BLOCKS[request.model]['G']) + 5
        if count*length + (count - 1)*gap > request.length:
            raise ValueError('p.173: the blocks do not fit on the rail length (overall block '
                             'length plus a G + 5 mm running gap per block)')
    return Part(request.code, request.kind, request.size, request.model, request.preload,
                request.accuracy, request.protection, request.length, count, request.cover_strip)


@dataclass(frozen=True)
class RailLayout:
    """Standard symmetric hole pattern from printed P and E (p.183).

    This is a specification, not a model or a measured dimension. A cut
    length requiring nonstandard ends needs a separate, cited end policy.
    """
    length: int
    pitch: float
    end: float
    centers: tuple[float, ...]


def standard_rail_layout(request):
    """Return only patterns that retain both printed end distances.

    L = 2E + (n - 1)P. Use exact decimal arithmetic because size 45
    prints a fractional pitch. Do not round a requested length or silently
    center a different pattern to make it fit.
    """
    from decimal import Decimal
    if request.kind not in ('rail', 'assembly'):
        raise ValueError('p.173: rail hole layout requires a rail or assembly code')
    if request.special_rail:
        raise ValueError('p.173: E special rail has no standard end-distance rule')
    spec = RAILS[request.size]
    pitch, end = (Decimal(spec[key]) for key in ('P', 'E'))
    span = Decimal(request.length) - 2 * end
    if span < 0 or span % pitch:
        raise ValueError('p.183: standard rail length must equal 2E + (n - 1)P; '
                         'nonstandard end distances are not specified')
    count = int(span / pitch) + 1
    centers = tuple(float(end + i * pitch) for i in range(count))
    return RailLayout(request.length, float(pitch), float(end), centers)
