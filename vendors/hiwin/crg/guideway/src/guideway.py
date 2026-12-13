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
with (DATA / 'end-jigs.csv').open() as stream:
    END_JIGS = {(row['size'], row['material']): row for row in csv.DictReader(stream)}
with (DATA / 'installation.csv').open() as stream:
    INSTALLATION = {row['size']: row for row in csv.DictReader(stream)}
with (DATA / 'protection-lengths.csv').open() as stream:
    PROTECTION_LENGTHS = {(row['model'], row['protection']): row for row in csv.DictReader(stream)}
with (DATA / 'protection-thickness.csv').open() as stream:
    PROTECTION_THICKNESS = {row['size']: row for row in csv.DictReader(stream)}
@dataclass(frozen=True)
class Block:
    code: str
    model: str
    size: str
    preload: str
    accuracy: str
    @property
    def spec(self):
        return BLOCKS[self.model]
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
                         r'([1-9][0-9]*)R([1-9][0-9]*)(E?)(Z0|ZA|ZB)(H|P|SP|UP)([IVXLCDM]+)?)'
                         r'(?:\+(ZZ|KK|DD))?\+CS', code)
    if not block:
        raise ValueError('p.173: CRG code requires a tabulated size and mounting type, '
                         'preload and accuracy; blocks/assemblies end in +CS; '
                         'rail mounting is R; protection is +ZZ, +KK or +DD')
    (model, size, special_block, preload, accuracy, count, length,
     special_rail, matched_preload, matched_accuracy, rails, protection) = block.groups()
    if model not in BLOCKS:
        raise ValueError('pp.183–185: block type, size and load/mounting combination is not tabulated')
    if rails and not re.fullmatch(r'M*(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})', rails):
        raise ValueError('p.173: matched rail count must use Roman numerals')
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


def parse(code, **opts):
    request = ordering(code)
    if request.kind == 'rail':
        raise ValueError('p.173: interchangeable rail requires a rail recipe; rails are not modeled')
    if request.special_block:
        raise ValueError('p.173: E special block has no standard dimension table; not modeled')
    if request.kind == 'assembly':
        raise ValueError('p.173: matched rail with blocks requires an assembly recipe; assemblies are not modeled')
    if request.protection != 'SS':
        raise ValueError('pp.178–179: optional seal extension is not modeled')
    return Block(request.code, request.model, request.size, request.preload, request.accuracy)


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
