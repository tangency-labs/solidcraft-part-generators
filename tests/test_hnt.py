"""US availability, honest measurement failure and shared seating geometry."""
import importlib
import unittest

from runtime import fieldtemplate
from runtime.table import read_csv

n = importlib.import_module('vendors.misumi.hnt.nut.src.nut')
c = importlib.import_module('vendors.misumi.hnt.nut.src.check')
t = importlib.import_module('vendors.misumi.hnt.nut.src.tables')


class HNT(unittest.TestCase):
    def test_fieldtemplate_reader_matches_checker(self):
        """Mirror each generator.rhai after matching, using only its own tables.

        Exhaust all printed type/thread products (including cross-size threads),
        defaults and refusal probes. These small products need no sampling cap.
        Template misses never enter Rhai, so compare exact messages only after
        a match; codes outside every template must still be checker refusals.
        """
        root = n.DATA.parent
        readers = []
        samples = {}
        for line in (root / 'codes.txt').read_text().splitlines():
            code = line.partition('#')[0].strip()
            if code:
                samples[code.lstrip('!')] = not code.startswith('!')

        for design in sorted((root / 'parametric').iterdir()):
            templates = fieldtemplate.load(design)
            types = {r['key']: r for r in read_csv(design / 'tables/types.csv')}
            sizes = {r['key']: r for r in read_csv(design / 'tables/sizes.csv')}
            readers.append((design.name, templates, types, sizes))
            threads = {m for row in list(types.values()) + list(sizes.values())
                       for m in row.get('threads', '').split('|') if m}
            for typ in types:
                for suffix in [''] + ['-' + m for m in sorted(threads | {'0', '03', '999'})]:
                    samples.setdefault(typ + suffix, None)

        def reader(name, fields, types, sizes):
            # Branches follow the corresponding Rhai resolve(), not src readers.
            typ = fields['part_type'].upper()
            if name == 'hnt-nut' and ('HNTTV' in typ or 'HNTTSN' in typ):
                page = {'5': '2710', '6': '2756', '8': '2796'}[typ[-1]]
                raise ValueError(typ + ': valid type, not modeled (2019 US p.' + page + ')')
            if name == 'hnst-stopper' and typ.startswith('SHNST'):
                raise ValueError('SHNST is not modeled: the 2019 US pages give no sectional drawing of the sheet clip')
            if name == 'hnst-stopper' and typ == 'HNST5' and fields.get('m') is None:
                raise ValueError('HNST5: valid type, not modeled (2019 US p.2711)')
            row = types.get(typ)
            if row is None:
                raise ValueError(n.REFUSAL)
            size = row['size']
            m = fields.get('m')
            if name == 'hnst-stopper':
                if m is not None:
                    raise ValueError(n.REFUSAL)
                return typ, size, typ, 0
            explicit = m is not None
            if m is None:
                if name not in ('hnt-nut', 'hnta-nut'):
                    raise ValueError(n.REFUSAL)
                m = row['default_m']
                if m == 'NONE':
                    raise ValueError(n.REFUSAL)
            m = str(m)
            if name in ('hntu-nut', 'shntu8-nut'):
                sold = row['threads'].split('|')
            else:
                sold = sizes[size]['threads'].split('|')
            if name == 'hnt-nut':
                if typ in ('HNTTSS6', 'HNTTZ6'):
                    sold = ['6']
                if typ in ('HNTTSS8', 'HNTTZ8'):
                    sold = ['8']
                if typ in ('HNTTSS5', 'HNTTZ5'):
                    sold = ['5']
            if name == 'hnta-nut':
                if typ in ('HNTASS6', 'HNTAZ6', 'HNTAV6'):
                    sold = ['6']
                if typ in ('HNTASS8', 'HNTAZ8', 'HNTAV8'):
                    sold = ['8']
                if typ in ('HNTASS5', 'HNTAZ5', 'HNTAV5'):
                    sold = ['5']
            if m not in sold or (name == 'shnte-nut' and typ == 'HNTE8' and m == '3'):
                raise ValueError(n.REFUSAL)
            return typ + ('-' + m if explicit else ''), size, typ, int(m)

        for code, expected in samples.items():
            for spelling in (code, code.lower()):
                with self.subTest(code=spelling):
                    matches = [(name, match[1], types, sizes)
                               for name, templates, types, sizes in readers
                               if (match := templates.match(spelling)) is not None]
                    self.assertLessEqual(len(matches), 1, 'ambiguous design ownership')
                    try:
                        part = n.parse(spelling)
                    except ValueError as checker:
                        self.assertIsNot(expected, True)
                        for name, fields, types, sizes in matches:
                            with self.assertRaises(ValueError) as routed:
                                reader(name, fields, types, sizes)
                            self.assertEqual(str(routed.exception), str(checker))
                    else:
                        self.assertIsNot(expected, False)
                        self.assertEqual(len(matches), 1)
                        name, fields, types, sizes = matches[0]
                        self.assertEqual(reader(name, fields, types, sizes),
                                         (part.code, part.size, part.part_type, part.m))
                        if hasattr(part, 'design_name'):
                            self.assertEqual(name, part.design_name)

    def test_every_printed_code_and_default(self):
        for s, threads in [('6', (3, 4, 5, 6)), ('8', (4, 5, 6, 8))]:
            for prefix in ('', 'PACK-'):
                for m in threads:
                    p = n.parse(prefix+'HNTT'+s+'-'+str(m))
                    self.assertEqual((p.size, p.m), (s, m))
                    self.assertEqual(n.TYPES[p.part_type]['material'], '1010 carbon steel')
            self.assertEqual(n.parse('HNTT'+s).m, int(s))
            self.assertIn(s, c.SPEC)

    def test_template_keeps_thread_separate_from_type(self):
        from runtime.fieldtemplate import load
        template = load(n.DATA.parent/'parametric/hnt-nut')
        for typ in n.TYPES:
            code = typ+'-'+n.TYPES[typ]['size']
            _, fields = template.match(code)
            self.assertEqual(fields['part_type'], typ)
            self.assertEqual(fields['m'], n.TYPES[typ]['size'])

    def test_material_and_finish_variants(self):
        for size in ('6', '8'):
            for typ in ('HNTTSS', 'HNTTZ'):
                p = n.parse(typ+size+'-'+size)
                self.assertEqual(p.m, int(size))
                with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                    n.parse(typ+size+'-4')
            self.assertIn('303', n.TYPES['HNTTSS'+size]['material'])

    def test_unsold_thread_sizes_and_packages(self):
        for s, sold in [('6', {3, 4, 5, 6}), ('8', {4, 5, 6, 8})]:
            for m in range(1, 13):
                if m in sold:
                    continue
                with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                    n.parse('HNTT'+s+'-'+str(m))
        for code in ['HNTT7-7', 'HNTT6-03', 'PACK-HNTT6', 'PACK-HNTT8']:
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                n.parse(code)

    def test_shared_series_not_duplicated_and_seating_clearances(self):
        for s, mouth in [('6', 8), ('8', 10)]:
            shared = n.series_values(s)
            spec = n.SIZES[s]
            self.assertEqual(shared['mouth'], mouth)
            self.assertLess(float(spec['neck']), shared['mouth'])
            self.assertLess(float(spec['width']), shared['cavity'])
            self.assertLessEqual(float(spec['thickness']), shared['depth'])
            self.assertFalse(set(spec) & {'mouth', 'lip', 'cavity', 'depth', 'core'})
            rows = t.tables('hnt-nut')['series.csv']
            row = next(r for r in rows[1:] if r[0] == s)
            self.assertEqual(row[1:], [shared[k] for k in rows[0][1:]])

    def test_missing_geometry_fails(self):
        rows = c.evaluate(n.parse('HNTT6-6'), {}, [], [None, None]).rows
        self.assertTrue(rows)
        self.assertTrue(all(not row[0] for row in rows))

    def test_printed_requirements_have_spec_rows(self):
        p = n.parse('HNTT8-8')
        rows = c.evaluate(p, {}, [], [None, None]).rows
        self.assertTrue(set(c.SPEC['8']).issubset({r[1] for r in rows}))
        self.assertIn('nominal thread hole M8', {r[1] for r in rows})
