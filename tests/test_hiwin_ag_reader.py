"""Offline mirrors of AG resolve(); actual Rhai execution remains a CI check."""
import functools
import importlib
import itertools
import re
import unittest
from pathlib import Path

from runtime import fieldtemplate
from runtime.table import read_csv

c = importlib.import_module('vendors.hiwin.ag.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'


@functools.cache
def package(design):
    return (fieldtemplate.load(design), (design / "generator.rhai").read_text(),
            read_csv(design / "tables/lengths.csv"))


def reader(design, code):
    templates, source, rows = package(design)
    match = templates.match(code)
    if match is None:
        raise ValueError(fieldtemplate.default_no_match(code, templates.name))
    f = match[1]
    # Keep the mirror tied to each reader's literal refusals and layout constants.
    messages = re.findall(r'refuse\("invalid", "([^"]+)"\)', source)
    def refuse(fragment):
        raise ValueError(next(m for m in messages if fragment in m))
    if f.get('load_type', 'H') != 'H':
        refuse('AG20C')
    if any(f.get(k) is not None for k in ('special_block', 'special_x', 'special_y')):
        refuse('special block')
    if f.get('options') is not None:
        refuse('dust protection')
    if f['x_mounting'] != 'R' or f['y_mounting'] != 'R':
        refuse('bottom-mounted')
    count = int(f['block_count'])
    if not 1 <= count <= 2:
        refuse('1 or 2 blocks')
    text = (f.get('matched_set') or 'I').upper()
    if count == 1 and (f.get('matched_set') or '').upper() == 'I':
        raise ValueError('p.203: a single rail per axis has no numeral, as in the other HIWIN series: order '
                         f"AG{design.name[3:].upper()}1R{f['x_length']}/R{f['y_length']}{f['preload'].upper()}P")
    rest, total = text, 0
    tokens = [('M', 1000), ('CM', 900), ('D', 500), ('CD', 400), ('C', 100),
              ('XC', 90), ('L', 50), ('XL', 40), ('X', 10), ('IX', 9),
              ('V', 5), ('IV', 4), ('I', 1)]
    for token, value in tokens:
        while rest.startswith(token):
            total += value
            rest = rest[len(token):]
    remaining, canonical = total, ''
    for token, value in tokens:
        while remaining >= value:
            canonical += token
            remaining -= value
    if not total or rest or canonical != text:
        refuse('canonical Roman')
    if total != count:
        refuse('each block sits')
    size = design.name[3:5]
    row = next(r for r in package(design)[2] if r['size'] == size)
    lengths = [int(f[k]) for k in ('x_length', 'y_length')]
    for length in lengths:
        if not 100 <= length <= int(row['maximum']):
            refuse('100 to 1200')
        if (length - 2 * int(row['end'])) % int(row['pitch']):
            refuse('standard end distance')
    needed = [int(v) for v in re.findall(r'needed = (\d+)', source)]
    if min(lengths) < needed[count - 1]:
        refuse('do not fit')
    gap = re.findall(r'half_gap = "([^"]+)"', source)[count - 1]
    params = dict(x_length=str(lengths[0]), y_length=str(lengths[1]), half_gap=gap,
                  x_holes=str((lengths[0] - 40) // int(row['pitch']) + 1),
                  y_holes=str((lengths[1] - 40) // int(row['pitch']) + 1),
                  block_count=str(count), preload_code=f['preload'], set_code=text)
    f.pop('matched_set', None)
    if count > 1:
        f['matched_set'] = text
    return templates.print(f, match[0]), 'N' + str(count), params


class AGReader(unittest.TestCase):
    def test_fieldtemplate_reader_matches_checker(self):
        codes = [line.partition('#')[0].strip().lstrip('!')
                 for line in (ROOT / 'codes.txt').read_text().splitlines()
                 if line.partition('#')[0].strip()]
        for design in sorted((ROOT / 'parametric').iterdir()):
            templates = fieldtemplate.load(design)
            manifest = templates.templates[0].parameters
            size = design.name[3:5]
            row = next(r for r in package(design)[2] if r['size'] == size)
            lengths = row['standard_lengths'].split('|')
            if row['conflicting_lengths'] != 'NONE':
                lengths += row['conflicting_lengths'].split('|')
            # Full printed-option product (at most 6,144 per design); no sampling.
            product = itertools.product(lengths, lengths, manifest['preload']['values'],
                                        (1, 2), ('I', 'II'), ('R', 'T'), ('R', 'T'))
            model = 'AG' + design.name[3:].upper()
            samples = codes + [f'{model}{n}{xm}{x}/{ym}{y}{z}P{roman}'
                               for x, y, z, n, roman, xm, ym in product]
            for code in samples:
                for spelling in (code, code.lower()):
                    if templates.match(spelling) is None:
                        continue  # This design does not own the code; test routing below.
                    with self.subTest(design=design.name, code=spelling):
                        try:
                            part = c.parse(spelling)
                        except ValueError as error:
                            with self.assertRaises(ValueError) as mirrored:
                                reader(design, spelling)
                            self.assertEqual(str(mirrored.exception), str(error))
                        else:
                            normalized, configuration, params = reader(design, spelling)
                            self.assertEqual(normalized, part.code)
                            self.assertEqual(configuration, 'N' + str(part.blocks))
                            expected = dict(x_length=str(part.x_length), y_length=str(part.y_length),
                                            block_count=str(part.blocks), preload_code=part.preload,
                                            set_code='I' * part.matched_rails)
                            expected['half_gap'] = str(c.station(c.SIZES[part.model]) / 2) if part.blocks == 2 else '0'
                            for axis in ('x', 'y'):
                                expected[axis + '_holes'] = str((getattr(part, axis + '_length') - 40) // int(c.LENGTHS[size]['pitch']) + 1)
                            self.assertEqual(params, expected)
        for code in codes:
            owners = [d for d in (ROOT / 'parametric').iterdir()
                      if fieldtemplate.load(d).match(code) is not None]
            if not owners:
                with self.assertRaises(ValueError):
                    c.parse(code)
