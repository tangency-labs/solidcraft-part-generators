"""Catalog ordering rules, independently of any design tables.

Pages 133 and 144, HIWIN G99TE24-2410. Special parts require a separate
manufacturer drawing and are refused rather than assigned standard geometry.
"""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
with (DATA / 'blocks.csv').open() as stream:
    BLOCKS = {r['model']: r for r in csv.DictReader(stream)}
SIZES = (15, 20, 25, 30, 35, 45)
with (DATA / 'seal-lengths.csv').open() as stream:
    SEALS = {r['family']: r for r in csv.DictReader(stream)}
with (DATA / 'lengths.csv').open() as stream:
    LENGTHS = {int(r['size']): r for r in csv.DictReader(stream)}


def sealed_length(model, options):
    """Overall block length: p.141 table 2-8-18 for DD, else the dimension row."""
    if 'DD' not in options:
        return float(BLOCKS[model]['L'])
    seal = SEALS[f'CG{model[3:5]}{model[5]}']
    return float(seal['DD_CS' if 'CS' in options else 'DD'])


def rail_pattern(size, length):
    """Standard equal end distances only; no invented custom E value."""
    if size not in LENGTHS:
        raise ValueError('p.144: rail size must be 15, 20, 25, 30, 35 or 45')
    row = LENGTHS[size]
    pitch, end = float(row['P']), float(row['E'])
    intervals = (length - 2 * end) / pitch
    if length > float(row['max_length']) or intervals < 0 or abs(intervals-round(intervals)) > 1e-9:
        raise ValueError('p.144: standard rail requires L=(n-1)P+2E, L<=4000; custom E requires a drawing')
    return pitch, end, round(intervals) + 1


@dataclass(frozen=True)
class Part:
    code: str
    kind: str
    size: int
    model: str | None
    length: int | None
    count: int
    mounting: str | None
    preload: str | None
    accuracy: str
    options: tuple
    matched_set: str | None = None


def parse(code):
    text = code.upper().strip()
    if any(ch.isdecimal() and ch not in '0123456789' for ch in text):
        raise ValueError('p.133: counts and lengths must use ASCII decimal digits 0–9')
    bits = text.split('+')
    base, options = bits[0], tuple(bits[1:])
    if any(o not in ('DD', 'CS', 'RC') for o in options) or len(set(options)) != len(options):
        raise ValueError('p.133: dust options are DD, CS and RC, without duplicates')
    if 'CS' in options and 'RC' in options:
        raise ValueError('p.133: select cover strip CS or reinforced cap RC')
    if re.search(r'(?:[AC]E|[0-9]E(?:Z0|ZA|ZB|SP|UP|C|H|P))', base):
        raise ValueError('p.133: special E block or rail requires its own manufacturer drawing')
    rail = re.fullmatch(r'CGR(15|20|25|30|35|45)(R|T)([0-9]+)(C|H|P)', base)
    if rail:
        size, mounting, length, accuracy = rail.groups()
        size, length = int(size), int(length)
        rail_pattern(size, length)
        if 'DD' in options:
            raise ValueError('p.133: DD is a block seal option')
        return Part(text, 'rail', size, None, length, 0, mounting, None, accuracy, options)
    block = re.fullmatch(r'(CG[HWL](15|20|25|30|35|45)[CH][AC])(.*)', base)
    if not block:
        raise ValueError('p.133: expected CG[HWL]<size>[CH][AC] block or CGR<size>[RT]<length><accuracy> rail')
    model, size, tail = block.groups()
    if model not in BLOCKS:
        raise ValueError('pp.145–148: this block type, size, load and mounting combination has no dimension row')
    single = re.fullmatch(r'(Z0|ZA)(C|H|P)', tail)
    if single:
        if any(o in options for o in ('CS','RC')):
            raise ValueError('p.133: CS and RC apply to rails or assemblies')
        preload, accuracy = single.groups()
        return Part(text, 'block', int(size), model, None, 1, None, preload, accuracy, options)
    assembly = re.fullmatch(r'([0-9]+)(R|T)([0-9]+)(Z0|ZA|ZB)(SP|UP|C|H|P)(VIII|VII|VI|IV|III|II|IX|V|I)?', tail)
    if not assembly:
        raise ValueError('p.133: interchangeable block needs Z0/ZA and C/H/P; assembly needs count, R/T, length, preload and accuracy; special E requires its own drawing')
    count, mounting, length, preload, accuracy, matched = assembly.groups()
    count, length = int(count), int(length)
    if count < 1:
        raise ValueError('p.133: an assembly needs at least one block')
    rail_pattern(int(size), length)
    needed = count * sealed_length(model, options) + (count + 1) * float(BLOCKS[model]['G'])
    if needed > length:
        raise ValueError('pp.144–148: blocks and grease nipples cannot fit on the specified rail length')
    return Part(text, 'assembly', int(size), model, length, count, mounting, preload, accuracy, options, matched)
