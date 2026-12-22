"""Exhaustive printed ordering fields, without building geometry.

The mirror follows Rhai's prefix/digit consumption rather than the checker's
regular expressions. Host execution of Rhai remains a CI check.
"""
from itertools import product
from pathlib import Path
import unittest

from runtime import fieldtemplate
from vendors.hiwin.qe.guideway.src import guideway as qe

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway'


def mirror(code):
    core, *options = code.split('+')
    prefix, tail = core[:3], core[3:]
    size, tail = tail[:2], tail[2:]
    block = None
    count = 0
    if prefix in ('QEH', 'QEW'):
        block, tail = prefix + size + tail[:2], tail[2:]
        kind, count = 'block', 1
        if tail[0].isdigit():
            digits = ''
            while tail and tail[0].isdigit():
                digits, tail = digits + tail[0], tail[1:]
            count, kind = int(digits), 'assembly'
    else:
        kind = 'rail'
    length = 0
    if kind != 'block':
        tail = tail[1:]  # R/U mounting
        digits = ''
        while tail and tail[0].isdigit():
            digits, tail = digits + tail[0], tail[1:]
        length = int(digits)
    preload = 'NONE'
    if kind != 'rail':
        preload, tail = tail[:2], tail[2:]
    accuracy = next(x for x in ('SP', 'UP', 'C', 'H', 'P') if tail.startswith(x))
    tail = tail[len(accuracy):]
    material = 'carbon steel'
    if tail.startswith('M'):
        material, tail = 'stainless steel', tail[1:]
    axes = {'': 1, 'II': 2, 'III': 3, 'IV': 4}[tail]
    return kind, size, block, count, length, preload, accuracy, material, axes, tuple(options)


class PrintedGrammar(unittest.TestCase):
    def test_all_printed_field_combinations(self):
        for key in qe.BLOCKS:
            materials = ('', 'M') if key[3:5] == '15' else ('',)
            for count, length, preload, accuracy, material, axes, option, mounting in product(
                    range(5), (100, 1000, 4000), ('Z0', 'ZA', 'ZB'),
                    ('C', 'H', 'P', 'SP', 'UP'), materials,
                    ('', 'II', 'III', 'IV'), ('', '+ZZ', '+DD', '+KK', '+RC', '+KK+RC'), ('R', 'U')):
                if not count and (length != 100 or axes or preload == 'ZB' or accuracy in ('SP', 'UP') or 'RC' in option or mounting == 'U'):
                    continue
                code = key + (f'{count}{mounting}{length}' if count else '') + preload + accuracy + material + axes + option
                if count and material and length > 2000:
                    with self.assertRaisesRegex(ValueError, 'p.56 note 4'):
                        qe.parse(code)
                    continue
                if mounting == 'U' and count:
                    with self.assertRaisesRegex(ValueError, 'U mounting'):
                        qe.parse(code)
                    continue
                if count and length == 100:
                    guard = next((x for x in ('ZZ', 'DD', 'KK') if x in option), 'SS')
                    spec, fitting = qe.PROTECTION[f'QE{key[3:6]}:{guard}'], float(qe.BLOCKS[key]['G'])
                    fits = float(spec['L_max']) < 100 if count == 1 else float(spec['L'])+fitting <= 100/count
                    if not fits:
                        with self.assertRaisesRegex(ValueError, 'p.114: the ordered blocks .* do not fit'):
                            qe.parse(code)
                        continue
                part = qe.parse(code)
                actual = (part.kind, part.size, part.block, part.count, part.length,
                          part.preload, part.accuracy, part.material, part.rails_per_axis, part.options)
                self.assertEqual(mirror(code), actual, code)
    def test_prefixes_and_shared_catalog_reader(self):
        catalogs = set()
        for folder in (ROOT/'parametric').iterdir():
            templates = fieldtemplate.load(folder)
            self.assertTrue(fieldtemplate.prefixes(templates.templates[0]))
            self.assertIsNone(templates.match('HFS5-2020-500'))
            self.assertIsNone(templates.match('EGR15R1000C'))
            self.assertIsNone(templates.match('QER15R1000C'))
            source = (folder/'generator.rhai').read_text()
            catalogs.add(source[source.index('fn catalog('):source.index('fn resolve(')])
            self.assertIn('let code = fields.series + fields.ordering_code;', source)
        self.assertEqual(len(catalogs), 1)

    def test_representative_rows_and_limits(self):
        codes = [line.split('#')[0].strip() for line in (ROOT/'codes.txt').read_text().splitlines()]
        valid = [qe.parse(c) for c in codes if c and not c.startswith('!')]
        self.assertLessEqual(len(valid), 200)
        self.assertLessEqual(sum(c.startswith('!') for c in codes), 60)
        self.assertEqual({(p.block, p.protection) for p in valid if p.block},
                         set(product(qe.BLOCKS, ('SS', 'ZZ', 'DD', 'KK'))))
        self.assertEqual({p.count for p in valid if p.kind == 'assembly'}, {1, 2, 3, 4})
